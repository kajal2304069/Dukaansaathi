"""Ledger / stock / reporting logic. Everything the API and the voice assistant do goes through here."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from .models import Customer, Product, Reminder, Transaction
from .timeutil import day_range, iso, to_ist, today_ist, utcnow

SALE_LIKE = ("sale", "udhaar")  # types that take goods out of stock


# ------------------------------------------------------------------ serializers
def tx_out(t: Transaction) -> dict:
    return {
        "id": t.id,
        "type": t.type,
        "amount": round(t.amount or 0, 2),
        "quantity": t.quantity,
        "unit": t.product.unit if t.product else None,
        "customer_id": t.customer_id,
        "customer_name": t.customer.name if t.customer else None,
        "product_id": t.product_id,
        "product_name": t.product.name if t.product else None,
        "product_name_hi": t.product.name_hi if t.product else None,
        "note": t.note,
        "source": t.source,
        "raw_text": t.raw_text,
        "created_at": iso(t.created_at),
    }


def product_out(p: Product) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "name_hi": p.name_hi,
        "aliases": p.aliases or "",
        "unit": p.unit,
        "stock": round(p.stock or 0, 3),
        "low_stock_threshold": p.low_stock_threshold,
        "price": p.price,
        "is_low": (p.stock or 0) <= (p.low_stock_threshold or 0),
    }


def reminder_out(r: Reminder) -> dict:
    return {"id": r.id, "text": r.text, "due_at": iso(r.due_at), "done": bool(r.done), "created_at": iso(r.created_at)}


# ------------------------------------------------------------------ balances
def balances_map(db: Session) -> Dict[int, float]:
    """customer_id -> outstanding udhaar (credit given minus repayments)."""
    rows = (
        db.query(Transaction.customer_id, Transaction.type, func.coalesce(func.sum(Transaction.amount), 0))
        .filter(Transaction.customer_id.isnot(None), Transaction.type.in_(["udhaar", "repayment"]))
        .group_by(Transaction.customer_id, Transaction.type)
        .all()
    )
    out: Dict[int, float] = {}
    for cid, typ, total in rows:
        out[cid] = out.get(cid, 0) + (total if typ == "udhaar" else -total)
    return {k: round(v, 2) for k, v in out.items()}


def customer_balance(db: Session, customer_id: int) -> float:
    return balances_map(db).get(customer_id, 0.0)


def customer_out(c: Customer, balance: float, last: Optional[datetime] = None) -> dict:
    return {"id": c.id, "name": c.name, "phone": c.phone, "balance": balance, "last_activity": iso(last), "created_at": iso(c.created_at)}


def list_customers(db: Session) -> List[dict]:
    bal = balances_map(db)
    last = dict(
        db.query(Transaction.customer_id, func.max(Transaction.created_at))
        .filter(Transaction.customer_id.isnot(None))
        .group_by(Transaction.customer_id)
        .all()
    )
    out = [customer_out(c, bal.get(c.id, 0.0), last.get(c.id)) for c in db.query(Customer).all()]
    out.sort(key=lambda c: (-c["balance"], c["name"].lower()))
    return out


def customer_ledger(db: Session, customer_id: int) -> List[dict]:
    txs = (
        db.query(Transaction)
        .filter(Transaction.customer_id == customer_id)
        .order_by(Transaction.created_at.asc(), Transaction.id.asc())
        .all()
    )
    running, rows = 0.0, []
    for t in txs:
        if t.type == "udhaar":
            running += t.amount
        elif t.type == "repayment":
            running -= t.amount
        d = tx_out(t)
        d["balance_after"] = round(running, 2)
        rows.append(d)
    rows.reverse()
    return rows


def get_or_create_customer(db: Session, name: str, phone: Optional[str] = None) -> Customer:
    name = " ".join(name.split()).title()
    existing = db.query(Customer).filter(func.lower(Customer.name) == name.lower()).first()
    if existing:
        return existing
    c = Customer(name=name, phone=phone)
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


def get_or_create_product(db: Session, name: str, unit: str = "piece") -> Product:
    name = " ".join(name.split()).title()
    existing = db.query(Product).filter(func.lower(Product.name) == name.lower()).first()
    if existing:
        return existing
    p = Product(name=name, aliases=name.lower(), unit=unit or "piece", stock=0, low_stock_threshold=5)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


# ------------------------------------------------------------------ transactions
def _stock_delta(db: Session, type_: str, product_id: Optional[int], quantity: Optional[float]) -> float:
    if not product_id or not quantity:
        return 0.0
    p = db.get(Product, product_id)
    if p is None:
        return 0.0
    avail = max(p.stock or 0, 0)
    if type_ in SALE_LIKE or type_ == "stock_out":
        return -min(quantity, avail)
    if type_ == "stock_in":
        return quantity
    return 0.0


def _apply_stock(db: Session, product_id: Optional[int], delta: float):
    if product_id and delta:
        p = db.get(Product, product_id)
        if p is not None:
            p.stock = round((p.stock or 0) + delta, 3)


def _check_refs(db: Session, customer_id, product_id):
    """The customer / item must exist in *this* shop (the session only sees this shop's rows)."""
    if customer_id and not db.get(Customer, customer_id):
        raise ValueError("Customer not found")
    if product_id and not db.get(Product, product_id):
        raise ValueError("Item not found")


def create_tx(
    db: Session,
    *,
    type: str,
    amount: float = 0,
    customer_id: Optional[int] = None,
    product_id: Optional[int] = None,
    quantity: Optional[float] = None,
    note: Optional[str] = None,
    source: str = "manual",
    raw_text: Optional[str] = None,
    created_at: Optional[datetime] = None,
) -> Transaction:
    if type not in ("sale", "udhaar", "repayment", "expense", "stock_in", "stock_out"):
        raise ValueError("Unknown transaction type")
    if type in ("udhaar", "repayment") and not customer_id:
        raise ValueError("Customer is required")
    if type in ("sale", "udhaar", "repayment", "expense") and (amount is None or amount <= 0):
        raise ValueError("Amount must be greater than zero")
    _check_refs(db, customer_id, product_id)
    delta = _stock_delta(db, type, product_id, quantity)
    _apply_stock(db, product_id, delta)
    tx = Transaction(
        type=type, amount=round(amount or 0, 2), customer_id=customer_id, product_id=product_id,
        quantity=quantity, stock_delta=delta, note=note, source=source, raw_text=raw_text,
        created_at=created_at or utcnow(),
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


def update_tx(db: Session, tx: Transaction, data: dict) -> Transaction:
    """Edit amount / note / customer / product / quantity. Stock is reversed and re-applied."""
    _check_refs(db, data.get("customer_id"), data.get("product_id"))
    _apply_stock(db, tx.product_id, -(tx.stock_delta or 0))
    if "amount" in data and data["amount"] is not None:
        if tx.type in ("sale", "udhaar", "repayment", "expense") and data["amount"] <= 0:
            raise ValueError("Amount must be greater than zero")
        tx.amount = round(data["amount"], 2)
    if "note" in data:
        tx.note = data["note"]
    if "customer_id" in data and tx.type in ("udhaar", "repayment") and data["customer_id"]:
        tx.customer_id = data["customer_id"]
    if "product_id" in data:
        tx.product_id = data["product_id"]
    if "quantity" in data:
        tx.quantity = data["quantity"]
    if data.get("created_at"):
        tx.created_at = data["created_at"]
    db.flush()
    tx.stock_delta = _stock_delta(db, tx.type, tx.product_id, tx.quantity)
    _apply_stock(db, tx.product_id, tx.stock_delta)
    db.commit()
    db.refresh(tx)
    return tx


def delete_tx(db: Session, tx: Transaction):
    _apply_stock(db, tx.product_id, -(tx.stock_delta or 0))
    db.delete(tx)
    db.commit()


def adjust_stock(db: Session, product: Product, delta: float, note: str = "Manual stock change", source="manual") -> Transaction:
    return create_tx(
        db, type="stock_in" if delta > 0 else "stock_out", product_id=product.id,
        quantity=abs(delta), note=note, source=source,
    )


# ------------------------------------------------------------------ reporting
def sums_by_type(db: Session, start: datetime, end: datetime) -> Dict[str, dict]:
    rows = (
        db.query(Transaction.type, func.coalesce(func.sum(Transaction.amount), 0), func.count())
        .filter(Transaction.created_at >= start, Transaction.created_at < end)
        .group_by(Transaction.type)
        .all()
    )
    return {t: {"amount": round(a, 2), "count": c} for t, a, c in rows}


def totals(db: Session, start: datetime, end: datetime) -> dict:
    s = sums_by_type(db, start, end)
    g = lambda k: s.get(k, {}).get("amount", 0.0)  # noqa: E731
    cash_sales, credit = g("sale"), g("udhaar")
    repay, exp = g("repayment"), g("expense")
    return {
        "sales": round(cash_sales + credit, 2),
        "cash_sales": cash_sales,
        "credit_given": credit,
        "repayments": repay,
        "expenses": exp,
        "cash_in": round(cash_sales + repay, 2),
        "net": round(cash_sales + repay - exp, 2),
        "tx_count": sum(v["count"] for v in s.values()),
    }


def low_stock(db: Session) -> List[dict]:
    items = [p for p in db.query(Product).all() if (p.stock or 0) <= (p.low_stock_threshold or 0)]
    items.sort(key=lambda p: (p.stock or 0) / max(p.low_stock_threshold or 1, 1))
    return [product_out(p) for p in items]


def total_udhaar(db: Session) -> dict:
    bal = balances_map(db)
    owing = {k: v for k, v in bal.items() if v > 0.005}
    return {"total": round(sum(owing.values()), 2), "count": len(owing)}


def top_udhaar(db: Session, n: int = 5) -> List[dict]:
    bal = balances_map(db)
    names = {c.id: c for c in db.query(Customer).all()}
    rows = sorted(((cid, v) for cid, v in bal.items() if v > 0.005 and cid in names), key=lambda x: -x[1])[:n]
    return [{"id": cid, "name": names[cid].name, "phone": names[cid].phone, "balance": v} for cid, v in rows]


def _day_label(d: date) -> str:
    return d.strftime("%a")


def daily_series(db: Session, days: int, end_day: Optional[date] = None) -> List[dict]:
    end_day = end_day or today_ist()
    out = []
    for i in range(days - 1, -1, -1):
        d = end_day - timedelta(days=i)
        s, e = day_range(d)
        tt = totals(db, s, e)
        out.append({"date": d.isoformat(), "label": _day_label(d), **tt})
    return out


def dashboard(db: Session) -> dict:
    today = today_ist()
    s, e = day_range(today)
    ys, ye = day_range(today - timedelta(days=1))
    recent = db.query(Transaction).order_by(Transaction.created_at.desc(), Transaction.id.desc()).limit(8).all()
    upcoming = (
        db.query(Reminder).filter(Reminder.done.is_(False)).order_by(Reminder.due_at.asc()).limit(3).all()
    )
    return {
        "date": today.isoformat(),
        "today": totals(db, s, e),
        "yesterday_sales": totals(db, ys, ye)["sales"],
        "pending_udhaar": total_udhaar(db),
        "low_stock": low_stock(db),
        "recent": [tx_out(t) for t in recent],
        "top_udhaar": top_udhaar(db, 5),
        "week": daily_series(db, 7),
        "reminders": [reminder_out(r) for r in upcoming],
    }


def summary(db: Session, period: str = "daily") -> dict:
    today = today_ist()
    if period == "weekly":
        start_day = today - timedelta(days=6)
        s, _ = day_range(start_day)
        _, e = day_range(today)
        days = daily_series(db, 7)
    else:
        start_day = today
        s, e = day_range(today)
        days = daily_series(db, 1)
    return {
        "period": period,
        "from": start_day.isoformat(),
        "to": today.isoformat(),
        "totals": totals(db, s, e),
        "days": days,
        "pending_udhaar": total_udhaar(db),
        "top_udhaar": top_udhaar(db, 5),
        "low_stock": low_stock(db),
    }


def customer_names_by_id(db: Session) -> Dict[int, str]:
    return {c.id: c.name for c in db.query(Customer).all()}
