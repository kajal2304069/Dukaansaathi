from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session

from . import assistant, gemini, services, stt
from .config import settings
from . import auth, tenancy  # noqa: F401  (tenancy registers the per-shop filters)
from .auth import create_shop, get_shop_db
from .db import Base, SessionLocal, engine
from .models import Customer, Product, Reminder, Shop, Transaction
from .seed import seed
from .timeutil import parse_iso

@asynccontextmanager
async def lifespan(_: FastAPI):
    tenancy.upgrade_old_database(engine)   # adds shop_id to databases made before logins existed
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        first = db.query(Shop).order_by(Shop.id).first()
        if first is None and (settings.SEED_DEMO or _has_old_rows(db)):
            # Demo store:  login  demo  /  password  demo123   (also adopts any data from before logins existed)
            first = create_shop(db, settings.SHOP_NAME, "Demo", "demo", "demo123", sample_data=False)
        if first is not None:
            tenancy.adopt_orphan_rows(engine, first.id)
            if settings.SEED_DEMO and first.login_id == "demo":
                db.info["shop_id"] = first.id
                seed(db)  # only fills an empty shop
                db.info.pop("shop_id", None)
    finally:
        db.close()
    yield


app = FastAPI(title="DukaanSaathi API", version="1.0.0", lifespan=lifespan)
app.include_router(auth.router)
app.add_middleware(CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])


# ---------------------------------------------------------------- schemas
class CustomerIn(BaseModel):
    name: str
    phone: Optional[str] = None


class CustomerPatch(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None


class ProductIn(BaseModel):
    name: str
    name_hi: Optional[str] = None
    aliases: str = ""
    unit: str = "kg"
    stock: float = 0
    low_stock_threshold: float = 5
    price: float = 0


class ProductPatch(BaseModel):
    name: Optional[str] = None
    name_hi: Optional[str] = None
    aliases: Optional[str] = None
    unit: Optional[str] = None
    stock: Optional[float] = None
    low_stock_threshold: Optional[float] = None
    price: Optional[float] = None


class AdjustIn(BaseModel):
    delta: float
    note: Optional[str] = None


class TxIn(BaseModel):
    type: str
    amount: float = 0
    customer_id: Optional[int] = None
    product_id: Optional[int] = None
    quantity: Optional[float] = None
    note: Optional[str] = None
    created_at: Optional[str] = None


class TxPatch(BaseModel):
    amount: Optional[float] = None
    note: Optional[str] = None
    customer_id: Optional[int] = None
    product_id: Optional[int] = None
    quantity: Optional[float] = None


class ReminderIn(BaseModel):
    text: str
    due_at: Optional[str] = None


class ReminderPatch(BaseModel):
    text: Optional[str] = None
    due_at: Optional[str] = None
    done: Optional[bool] = None


class InterpretIn(BaseModel):
    text: str
    lang: str = "hn"
    pending: Optional[Dict[str, Any]] = None


class PreviewIn(BaseModel):
    intent: str
    entities: Dict[str, Any]
    lang: str = "hn"


class ExecuteIn(BaseModel):
    intent: str
    entities: Dict[str, Any]
    lang: str = "hn"
    raw_text: Optional[str] = None
    client_id: Optional[str] = None


def _has_old_rows(db) -> bool:
    return bool(db.query(Customer).count() or db.query(Product).count())


def _bad(exc: Exception):
    return HTTPException(status_code=400, detail=str(exc))


# ---------------------------------------------------------------- meta
@app.get("/api/health")
def health():
    return {
        "ok": True,
        "stt": stt.available(),
        "stt_model": settings.WHISPER_MODEL,
        "gemini": gemini.enabled(),
        "db": "postgres" if "postgresql" in settings.DATABASE_URL else "sqlite",
        "shop_name": settings.SHOP_NAME,
        "demo": settings.SEED_DEMO,
    }


@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_shop_db)):
    return services.dashboard(db)


@app.get("/api/summary")
def summary(period: str = "daily", db: Session = Depends(get_shop_db)):
    return services.summary(db, "weekly" if period == "weekly" else "daily")


# ---------------------------------------------------------------- customers
@app.get("/api/customers")
def customers(db: Session = Depends(get_shop_db)):
    return services.list_customers(db)


@app.post("/api/customers")
def create_customer(body: CustomerIn, db: Session = Depends(get_shop_db)):
    if not body.name.strip():
        raise HTTPException(400, "Name is required")
    c = services.get_or_create_customer(db, body.name, body.phone)
    if body.phone and not c.phone:
        c.phone = body.phone
        db.commit()
    return services.customer_out(c, services.customer_balance(db, c.id))


@app.get("/api/customers/{cid}")
def customer_detail(cid: int, db: Session = Depends(get_shop_db)):
    c = db.get(Customer, cid)
    if not c:
        raise HTTPException(404, "Customer not found")
    return {**services.customer_out(c, services.customer_balance(db, cid)), "ledger": services.customer_ledger(db, cid)}


@app.patch("/api/customers/{cid}")
def patch_customer(cid: int, body: CustomerPatch, db: Session = Depends(get_shop_db)):
    c = db.get(Customer, cid)
    if not c:
        raise HTTPException(404, "Customer not found")
    if body.name is not None and body.name.strip():
        c.name = " ".join(body.name.split()).title()
    if body.phone is not None:
        c.phone = body.phone
    db.commit()
    return services.customer_out(c, services.customer_balance(db, cid))


@app.delete("/api/customers/{cid}")
def delete_customer(cid: int, db: Session = Depends(get_shop_db)):
    c = db.get(Customer, cid)
    if not c:
        raise HTTPException(404, "Customer not found")
    if db.query(Transaction).filter(Transaction.customer_id == cid).count():
        raise HTTPException(400, "This customer has transactions. Delete those first.")
    db.delete(c)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- products
@app.get("/api/products")
def products(db: Session = Depends(get_shop_db)):
    return [services.product_out(p) for p in db.query(Product).order_by(Product.name).all()]


@app.post("/api/products")
def create_product(body: ProductIn, db: Session = Depends(get_shop_db)):
    if not body.name.strip():
        raise HTTPException(400, "Name is required")
    p = Product(name=body.name.strip().title(), name_hi=body.name_hi, aliases=body.aliases or body.name.lower(), unit=body.unit,
                stock=0, low_stock_threshold=body.low_stock_threshold, price=body.price)
    db.add(p)
    db.commit()
    db.refresh(p)
    if body.stock:
        services.adjust_stock(db, p, body.stock, "Opening stock")
        db.refresh(p)
    return services.product_out(p)


@app.patch("/api/products/{pid}")
def patch_product(pid: int, body: ProductPatch, db: Session = Depends(get_shop_db)):
    p = db.get(Product, pid)
    if not p:
        raise HTTPException(404, "Item not found")
    data = body.model_dump(exclude_unset=True)
    new_stock = data.pop("stock", None)
    for k, v in data.items():
        setattr(p, k, v)
    db.commit()
    if new_stock is not None and abs(new_stock - (p.stock or 0)) > 1e-9:
        services.adjust_stock(db, p, new_stock - (p.stock or 0), "Stock corrected")  # keeps history honest
        db.refresh(p)
    return services.product_out(p)


@app.post("/api/products/{pid}/adjust")
def adjust_product(pid: int, body: AdjustIn, db: Session = Depends(get_shop_db)):
    p = db.get(Product, pid)
    if not p:
        raise HTTPException(404, "Item not found")
    if body.delta == 0:
        raise HTTPException(400, "Change cannot be zero")
    services.adjust_stock(db, p, body.delta, body.note or "Manual stock change")
    db.refresh(p)
    return services.product_out(p)


@app.delete("/api/products/{pid}")
def delete_product(pid: int, db: Session = Depends(get_shop_db)):
    p = db.get(Product, pid)
    if not p:
        raise HTTPException(404, "Item not found")
    db.query(Transaction).filter(Transaction.product_id == pid).update({"product_id": None, "stock_delta": 0})
    db.delete(p)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- transactions
@app.get("/api/transactions")
def transactions(type: Optional[str] = None, customer_id: Optional[int] = None, limit: int = 100, offset: int = 0, db: Session = Depends(get_shop_db)):
    q = db.query(Transaction)
    if type:
        q = q.filter(Transaction.type == type)
    if customer_id:
        q = q.filter(Transaction.customer_id == customer_id)
    rows = q.order_by(Transaction.created_at.desc(), Transaction.id.desc()).offset(offset).limit(min(limit, 500)).all()
    return [services.tx_out(t) for t in rows]


@app.post("/api/transactions")
def create_transaction(body: TxIn, db: Session = Depends(get_shop_db)):
    try:
        tx = services.create_tx(db, type=body.type, amount=body.amount, customer_id=body.customer_id, product_id=body.product_id,
                                quantity=body.quantity, note=body.note, source="manual", created_at=parse_iso(body.created_at))
    except ValueError as exc:
        raise _bad(exc)
    return services.tx_out(tx)


@app.patch("/api/transactions/{tid}")
def patch_transaction(tid: int, body: TxPatch, db: Session = Depends(get_shop_db)):
    tx = db.get(Transaction, tid)
    if not tx:
        raise HTTPException(404, "Transaction not found")
    try:
        tx = services.update_tx(db, tx, body.model_dump(exclude_unset=True))
    except ValueError as exc:
        raise _bad(exc)
    return services.tx_out(tx)


@app.delete("/api/transactions/{tid}")
def delete_transaction(tid: int, db: Session = Depends(get_shop_db)):
    tx = db.get(Transaction, tid)
    if not tx:
        raise HTTPException(404, "Transaction not found")
    services.delete_tx(db, tx)
    return {"ok": True}


# ---------------------------------------------------------------- reminders
@app.get("/api/reminders")
def reminders(db: Session = Depends(get_shop_db)):
    rows = db.query(Reminder).order_by(Reminder.done.asc(), Reminder.due_at.asc()).all()
    return [services.reminder_out(r) for r in rows]


@app.post("/api/reminders")
def create_reminder(body: ReminderIn, db: Session = Depends(get_shop_db)):
    if not body.text.strip():
        raise HTTPException(400, "Text is required")
    r = Reminder(text=body.text.strip(), due_at=parse_iso(body.due_at))
    db.add(r)
    db.commit()
    db.refresh(r)
    return services.reminder_out(r)


@app.patch("/api/reminders/{rid}")
def patch_reminder(rid: int, body: ReminderPatch, db: Session = Depends(get_shop_db)):
    r = db.get(Reminder, rid)
    if not r:
        raise HTTPException(404, "Reminder not found")
    data = body.model_dump(exclude_unset=True)
    if "text" in data and data["text"]:
        r.text = data["text"].strip()
    if "due_at" in data:
        r.due_at = parse_iso(data["due_at"])
    if "done" in data:
        r.done = bool(data["done"])
    db.commit()
    return services.reminder_out(r)


@app.delete("/api/reminders/{rid}")
def delete_reminder(rid: int, db: Session = Depends(get_shop_db)):
    r = db.get(Reminder, rid)
    if not r:
        raise HTTPException(404, "Reminder not found")
    db.delete(r)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- voice assistant
@app.post("/api/stt")
def speech_to_text(audio: UploadFile = File(...), lang: str = Form("hn"), db: Session = Depends(get_shop_db)):
    if not stt.available():
        raise HTTPException(503, "Whisper is not installed on the server")
    data = audio.file.read()
    if len(data) < 800:
        return {"text": "", "confidence": 0, "no_speech": 1, "language": None}
    suffix = ".mp4" if "mp4" in (audio.content_type or "") else ".webm"
    names = [c.name for c in db.query(Customer).limit(12).all()]
    try:
        return stt.transcribe(data, suffix, lang, names)
    except Exception as exc:
        raise HTTPException(500, f"Could not transcribe: {exc}")


@app.post("/api/interpret")
def interpret(body: InterpretIn, db: Session = Depends(get_shop_db)):
    return assistant.interpret(db, body.text, body.lang, body.pending)


@app.post("/api/preview")
def preview(body: PreviewIn, db: Session = Depends(get_shop_db)):
    try:
        return assistant.preview(db, body.intent, body.entities, body.lang)
    except ValueError as exc:
        raise _bad(exc)


@app.post("/api/execute")
def execute(body: ExecuteIn, db: Session = Depends(get_shop_db)):
    try:
        return assistant.execute(db, body.intent, body.entities, body.lang, body.raw_text, body.client_id)
    except ValueError as exc:
        raise _bad(exc)


# ---------------------------------------------------------------- serve the built frontend (production)
_dist: Path = settings.FRONTEND_DIST
if _dist.exists():
    app.mount("/assets", StaticFiles(directory=_dist / "assets"), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        f = _dist / path
        if path and f.is_file() and _dist in f.resolve().parents:
            return FileResponse(f)
        return FileResponse(_dist / "index.html")
