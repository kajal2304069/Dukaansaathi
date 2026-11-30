"""Conversation logic: sentence -> (answer | follow-up question | confirmation card) -> execute.

Nothing that changes money or stock is ever saved from interpret(); it only proposes. execute() is
called after the shopkeeper confirms the card.
"""
from __future__ import annotations

import re
from collections import OrderedDict
from datetime import datetime
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from . import gemini, nlu, services
from .i18n import inr_plain, norm_lang, say, say_q, unit_label, when_label
from .models import Customer, Product, Reminder
from .timeutil import IST, day_range, ist_now, parse_iso, today_ist, utcnow

REQUIRED = {
    "udhaar": ["customer", "amount"],
    "repayment": ["customer", "amount"],
    "sale": ["amount"],
    "expense": ["amount"],
    "stock_add": ["product", "quantity"],
    "stock_remove": ["product", "quantity"],
    "reminder": ["text"],
    "balance_customer": ["customer"],
    "stock_query": ["product"],
}
SIMPLE_ANSWERS = ("balance_total", "today_sales", "today_expense", "low_stock", "summary", "reminders_list")
_DONE: "OrderedDict[str, dict]" = OrderedDict()  # client_id -> result (stops double-taps from saving twice)


# ------------------------------------------------------------------ context helpers
def load_ctx(db: Session) -> dict:
    customers = [{"id": c.id, "name": c.name} for c in db.query(Customer).all()]
    products = [{"id": p.id, "name": p.name, "name_hi": p.name_hi, "aliases": p.aliases or "", "unit": p.unit} for p in db.query(Product).all()]
    return {
        "customers": customers, "products": products,
        "cmap": {c["id"]: c for c in customers}, "pmap": {p["id"]: p for p in products},
    }


def pname(p: dict, lang: str) -> str:
    return p["name_hi"] if lang == "hi" and p.get("name_hi") else p["name"]


def _tok(name: str):
    toks = re.findall(r"[a-z]+", nlu.normalize(name))
    return toks, [nlu.light(t) for t in toks]


def resolve_entities(ctx: dict, intent: str, e: dict) -> dict:
    """Make sure customer / product / quantity unit are consistent and linked to real rows."""
    e = dict(e)
    # ---- customer
    cid = e.get("customer_id")
    if cid and cid in ctx["cmap"]:
        stored = ctx["cmap"][cid]["name"]
        if e.get("customer_name") and e["customer_name"].strip().lower() != stored.lower():
            e.pop("customer_id")  # name was edited -> look it up again
        else:
            e["customer_name"], e["new_customer"] = stored, False
    elif cid:
        e.pop("customer_id")
    if not e.get("customer_id") and e.get("customer_name"):
        toks, lt = _tok(e["customer_name"])
        m = nlu.match_customer(toks, lt, ctx["customers"], set())
        if m["status"] == "matched":
            e.update(customer_id=m["data"]["id"], customer_name=m["data"]["name"], new_customer=False)
            e.pop("customer_options", None)
        elif m["status"] == "uncertain":
            e["customer_options"] = [c["name"] for c in m["data"]]
            e.pop("customer_name", None)
            e.pop("new_customer", None)
        else:
            e["customer_name"] = " ".join(e["customer_name"].split()).title()
            e["new_customer"] = True
    # ---- product
    pid = e.get("product_id")
    if pid and pid not in ctx["pmap"]:
        e.pop("product_id")
        pid = None
    if not pid and e.get("product_name"):
        toks, lt = _tok(e["product_name"])
        prod, _ = nlu.match_product(toks, lt, ctx["products"])
        if prod:
            e.update(product_id=prod["id"], product_name=prod["name"])
            e.pop("new_product", None)
        elif intent == "stock_add":
            e["product_name"] = " ".join(e["product_name"].split()).title()
            e["new_product"] = True
        else:
            e.pop("product_name", None)
            e.pop("quantity", None)
    if e.get("product_id"):
        prod = ctx["pmap"][e["product_id"]]
        e["product_name"] = prod["name"]
        e.pop("new_product", None)
        if e.get("spoken_unit") and e.get("quantity"):
            e["quantity"] = nlu.convert_qty(e["quantity"], e["spoken_unit"], prod["unit"])
        e["unit"] = prod["unit"]
    elif e.get("spoken_unit"):
        e["unit"] = e["spoken_unit"]
    e.pop("spoken_unit", None)
    if e.get("amount") is not None:
        try:
            e["amount"] = round(float(e["amount"]), 2)
        except (TypeError, ValueError):
            e["amount"] = None
    return e


def missing_slots(intent: str, e: dict) -> List[str]:
    out = []
    for s in REQUIRED.get(intent, []):
        if s == "customer" and not (e.get("customer_id") or e.get("customer_name")):
            out.append(s)
        elif s == "amount" and not (e.get("amount") and e["amount"] > 0):
            out.append(s)
        elif s == "product" and not (e.get("product_id") or e.get("product_name")):
            out.append(s)
        elif s == "quantity" and not (e.get("quantity") and e["quantity"] > 0):
            out.append(s)
        elif s == "text" and not e.get("text"):
            out.append(s)
    return out


# ------------------------------------------------------------------ response builders
def _clarify(intent, e, miss, lang, transcript):
    slot = miss[0]
    if slot == "customer" and e.get("customer_options"):
        r = say("ask_customer_choice", lang, names=" / ".join(e["customer_options"]))
    else:
        r = say(f"ask_{slot}", lang)
    return {"kind": "clarify", "intent": intent, "missing": slot, "entities": e, "reply": r["text"], "speech": r["speech"],
            "options": e.get("customer_options"), "transcript": transcript,
            "pending": {"stage": "clarify", "intent": intent, "entities": e, "missing": miss}}


def _answer(intent, r, data=None, view=None, transcript=None):
    return {"kind": "answer", "intent": intent, "reply": r["text"], "speech": r["speech"], "data": data or {}, "view": view, "transcript": transcript}


def _confirm(db: Session, ctx: dict, intent: str, e: dict, lang: str, transcript: Optional[str] = None) -> dict:
    now = ist_now()
    amount, qty, unit = e.get("amount"), e.get("quantity"), e.get("unit") or ""
    pv = {
        "customer_name": e.get("customer_name"), "new_customer": bool(e.get("new_customer")),
        "product_name": None, "new_product": bool(e.get("new_product")),
        "amount": amount, "quantity": qty, "unit": unit, "unit_label": unit_label(unit, lang),
        "note": e.get("note"), "text": e.get("text"), "when_label": None,
        "balance_before": None, "balance_after": None, "stock_before": None, "stock_after": None, "warnings": [],
    }
    prod = ctx["pmap"].get(e.get("product_id")) if e.get("product_id") else None
    pv["product_name"] = pname(prod, lang) if prod else e.get("product_name")
    name = e.get("customer_name") or ""
    warns: List[str] = []

    if intent in ("udhaar", "repayment"):
        bal = services.customer_balance(db, e["customer_id"]) if e.get("customer_id") else 0.0
        pv["balance_before"] = bal
        pv["balance_after"] = round(bal + amount if intent == "udhaar" else bal - amount, 2)
        if e.get("new_customer"):
            warns.append(say("warn_new_customer", lang, name=name)["text"])
        if intent == "repayment" and amount > max(bal, 0) + 0.005:
            warns.append(say("warn_exceeds", lang, name=name, bal_m=max(bal, 0))["text"])
    if prod and qty and intent in ("sale", "udhaar", "stock_add", "stock_remove"):
        stock = db.get(Product, prod["id"]).stock
        pv["stock_before"] = stock
        pv["stock_after"] = round(stock + qty, 3) if intent == "stock_add" else round(stock - min(qty, max(stock, 0)), 3)
        if intent != "stock_add" and qty > stock:
            warns.append(say_q("warn_low_stock", lang, max(stock, 0), unit)["text"])
    if e.get("new_product"):
        warns.append(say("warn_new_product", lang, name=e.get("product_name") or "")["text"])

    if intent == "udhaar":
        r = say("confirm_udhaar", lang, name=name, amount_m=amount)
    elif intent == "repayment":
        r = say("confirm_repayment", lang, name=name, amount_m=amount)
    elif intent == "sale":
        r = say("confirm_sale", lang, amount_m=amount)
    elif intent == "expense":
        r = say("confirm_expense", lang, amount_m=amount, note=e.get("note") or "Kharcha")
        pv["note"] = e.get("note") or "Kharcha"
    elif intent in ("stock_add", "stock_remove"):
        r = say_q(f"confirm_{intent}", lang, qty, unit, product=pv["product_name"])
    elif intent == "reminder":
        dt = datetime.fromisoformat(e["due_at"]).astimezone(IST) if e.get("due_at") else now
        pv["when_label"] = when_label(dt, lang, now)
        r = say("confirm_reminder", lang, text=e["text"], when=pv["when_label"])
    else:
        raise ValueError("Cannot confirm " + intent)
    pv["warnings"] = warns
    return {"kind": "confirm", "intent": intent, "entities": e, "preview": pv, "reply": r["text"], "speech": r["speech"],
            "transcript": transcript, "pending": {"stage": "confirm", "intent": intent, "entities": e}}


def _answer_balance_customer(db, e, lang, transcript):
    if e.get("new_customer") or not e.get("customer_id"):
        return _answer("balance_customer", say("customer_not_found", lang, name=e.get("customer_name") or "?"), view="ledger", transcript=transcript)
    bal = services.customer_balance(db, e["customer_id"])
    if bal > 0.005:
        r = say("balance_customer", lang, name=e["customer_name"], bal_m=bal)
    elif bal < -0.005:
        r = say("balance_advance", lang, name=e["customer_name"], bal_m=abs(bal))
    else:
        r = say("balance_clear", lang, name=e["customer_name"])
    return _answer("balance_customer", r, {"customer_id": e["customer_id"], "balance": bal}, "ledger", transcript)


def _answer_simple(db, ctx, intent, e, lang, transcript):
    today = today_ist()
    if intent == "balance_total":
        tot = services.total_udhaar(db)
        top = services.top_udhaar(db, 1)
        if not tot["count"]:
            return _answer(intent, say("balance_total_none", lang), tot, "ledger", transcript)
        return _answer(intent, say("balance_total", lang, bal_m=tot["total"], n=tot["count"], top=top[0]["name"]), tot, "ledger", transcript)
    if intent in ("today_sales", "today_expense"):
        day = e.get("day", "today")
        if day == "week":
            tt = services.summary(db, "weekly")["totals"]
        else:
            from datetime import timedelta
            d = today if day == "today" else today - timedelta(days=1)
            s, en = day_range(d)
            tt = services.totals(db, s, en)
        if intent == "today_sales":
            r = say({"today": "sales_today", "yesterday": "sales_yesterday", "week": "sales_week"}[day], lang,
                    sales_m=tt["sales"], cash_m=tt["cash_sales"], credit_m=tt["credit_given"])
        else:
            r = say({"today": "expense_today", "yesterday": "expense_yesterday", "week": "expense_week"}[day], lang, exp_m=tt["expenses"])
        return _answer(intent, r, tt, "summary", transcript)
    if intent == "low_stock":
        items = services.low_stock(db)
        if not items:
            return _answer(intent, say("low_stock_none", lang), {"items": []}, "stock", transcript)
        names = ", ".join(i["name_hi"] if lang == "hi" and i.get("name_hi") else i["name"] for i in items)
        return _answer(intent, say("low_stock_list", lang, items=names), {"items": items}, "stock", transcript)
    if intent == "summary":
        period = e.get("period", "daily")
        s = services.summary(db, period)
        t = s["totals"]
        r = say("summary_weekly" if period == "weekly" else "summary_daily", lang, sales_m=t["sales"], cash_in_m=t["cash_in"],
                exp_m=t["expenses"], udhaar_m=s["pending_udhaar"]["total"])
        return _answer(intent, r, s, "summary", transcript)
    if intent == "reminders_list":
        rows = db.query(Reminder).filter(Reminder.done.is_(False)).order_by(Reminder.due_at.asc()).all()
        if not rows:
            return _answer(intent, say("reminders_none", lang), {}, "reminders", transcript)
        return _answer(intent, say("reminders_list", lang, n=len(rows), items="; ".join(r.text for r in rows[:5])), {}, "reminders", transcript)
    raise ValueError(intent)


def _step(db, ctx, intent, e, lang, transcript):
    e = resolve_entities(ctx, intent, e)
    miss = missing_slots(intent, e)
    if miss:
        return _clarify(intent, e, miss, lang, transcript)
    if intent == "balance_customer":
        return _answer_balance_customer(db, e, lang, transcript)
    if intent == "stock_query":
        prod = ctx["pmap"].get(e.get("product_id"))
        if not prod:
            return _clarify(intent, e, ["product"], lang, transcript)
        stock = db.get(Product, prod["id"]).stock
        r = say_q("stock_level", lang, stock, prod["unit"], product=pname(prod, lang))
        return _answer(intent, r, {"stock": stock}, "stock", transcript)
    return _confirm(db, ctx, intent, e, lang, transcript)


# ------------------------------------------------------------------ slot filling
def _fill_slots(pending: dict, text: str, p: dict) -> Optional[tuple]:
    intent, e, miss = pending["intent"], dict(pending["entities"]), pending.get("missing") or []
    if not miss:
        return None
    slot, nums = miss[0], p["numbers"]
    if slot == "amount":
        v = nlu.amount_from(nums)
        if not v:
            return None
        e["amount"] = v
    elif slot == "quantity":
        q = nlu.quantity_from(nums)
        if not q:
            return None
        e["quantity"], e["spoken_unit"] = q["value"], q.get("unit")
    elif slot == "customer":
        m = p["match"]["customer"]
        if m["status"] == "matched":
            e.update(customer_id=m["data"]["id"], customer_name=m["data"]["name"], new_customer=False)
        else:
            nm = nlu.name_from_text(text)
            if not nm:
                return None
            e.update(customer_name=nm)
            e.pop("customer_id", None)
        e.pop("customer_options", None)
    elif slot == "product":
        prod = p["match"]["product"]
        if prod:
            e.update(product_id=prod["id"], product_name=prod["name"])
        else:
            nm = nlu.name_from_text(text)
            if not nm:
                return None
            e["product_name"] = nm
            e.pop("product_id", None)
    elif slot == "text":
        if not text.strip():
            return None
        e["text"] = text.strip().capitalize()
    return intent, e


# ------------------------------------------------------------------ public API
def interpret(db: Session, text: str, lang: str, pending: Optional[dict] = None) -> dict:
    lang = norm_lang(lang)
    text = (text or "").strip()
    if not text:
        r = say("unclear", lang)
        return {"kind": "unknown", "reply": r["text"], "speech": r["speech"], "transcript": text}
    ctx = load_ctx(db)
    p = nlu.parse(text, ctx["customers"], ctx["products"])
    stage = (pending or {}).get("stage")

    if stage == "confirm":
        if p["intent"] == "yes":
            return {"kind": "yes", "transcript": text}
        if p["intent"] == "no":
            pe = pending["intent"]
            amt = nlu.amount_from(p["numbers"]) if p["numbers"] else None
            if amt and pe in ("udhaar", "repayment", "sale", "expense"):  # "nahi, 600 rupaye" = correction
                e = dict(pending["entities"])
                e["amount"] = amt
                return _step(db, ctx, pe, e, lang, text)
            r = say("cancelled", lang)
            return {"kind": "cancelled", "reply": r["text"], "speech": r["speech"], "transcript": text}
    elif stage == "clarify":
        if p["intent"] == "no":
            r = say("cancelled", lang)
            return {"kind": "cancelled", "reply": r["text"], "speech": r["speech"], "transcript": text}
        filled = _fill_slots(pending, text, p)
        if filled and not (p["intent"] not in ("unknown", "yes", "no") and p["intent"] != pending["intent"] and not p["numbers"]):
            return _step(db, ctx, filled[0], filled[1], lang, text)

    intent, e = p["intent"], dict(p["entities"])
    if intent in ("yes", "no"):
        r = say("nothing_pending" if intent == "yes" else "cancelled", lang)
        return {"kind": "unknown", "reply": r["text"], "speech": r["speech"], "transcript": text}
    if intent == "unknown":
        g = gemini.parse(text, ctx["customers"], ctx["products"])
        if g:
            intent = g["intent"]
            e = {"customer_name": g.get("customer_name"), "amount": g.get("amount"), "product_name": g.get("product_name"),
                 "quantity": g.get("quantity"), "spoken_unit": g.get("unit"), "note": g.get("note"), "text": g.get("reminder_text"),
                 "period": g.get("period") or "daily"}
            e = {k: v for k, v in e.items() if v not in (None, "")}
            if intent == "reminder":
                toks = re.findall(r"\d+(?:\.\d+)?|[a-z]+", nlu.normalize(text))
                dt, _ = nlu.parse_when([nlu.light(t) for t in toks], ist_now())
                e["due_at"] = dt.isoformat()
    if intent in SIMPLE_ANSWERS:
        return _answer_simple(db, ctx, intent, e, lang, text)
    if intent in REQUIRED:
        return _step(db, ctx, intent, e, lang, text)
    r = say("unclear", lang)
    return {"kind": "unknown", "reply": r["text"], "speech": r["speech"], "transcript": text}


def preview(db: Session, intent: str, entities: dict, lang: str) -> dict:
    lang = norm_lang(lang)
    ctx = load_ctx(db)
    if intent not in REQUIRED:
        raise ValueError("Unknown intent")
    return _step(db, ctx, intent, entities, lang, None)


def execute(db: Session, intent: str, entities: dict, lang: str, raw_text: Optional[str] = None, client_id: Optional[str] = None) -> dict:
    lang = norm_lang(lang)
    if client_id:
        client_id = f"{db.info.get('shop_id')}:{client_id}"
    if client_id and client_id in _DONE:
        r = say("already_saved", lang)
        return {**_DONE[client_id], "duplicate": True, "reply": r["text"], "speech": r["speech"]}
    ctx = load_ctx(db)
    e = resolve_entities(ctx, intent, entities)
    miss = missing_slots(intent, e)
    if miss:
        raise ValueError("Missing: " + ", ".join(miss))
    out: dict = {"ok": True, "intent": intent}

    if intent in ("udhaar", "repayment"):
        if e.get("customer_id"):
            cust = db.get(Customer, e["customer_id"])
        else:
            cust = services.get_or_create_customer(db, e["customer_name"])
        tx = services.create_tx(db, type=intent, amount=e["amount"], customer_id=cust.id, product_id=e.get("product_id"),
                                quantity=e.get("quantity"), note=e.get("note"), source="voice", raw_text=raw_text)
        bal = services.customer_balance(db, cust.id)
        if intent == "udhaar":
            r = say("done_udhaar", lang, name=cust.name, bal_m=bal)
        elif bal > 0.005:
            r = say("done_repayment", lang, name=cust.name, bal_m=bal)
        else:
            r = say("done_repayment_clear", lang, name=cust.name)
        out.update(transaction=services.tx_out(tx), balance=bal)
    elif intent in ("sale", "expense"):
        tx = services.create_tx(db, type=intent, amount=e["amount"], product_id=e.get("product_id"), quantity=e.get("quantity"),
                                note=e.get("note"), source="voice", raw_text=raw_text)
        if intent == "sale":
            s, en = day_range(today_ist())
            r = say("done_sale", lang, amount_m=e["amount"], total_m=services.totals(db, s, en)["sales"])
        else:
            r = say("done_expense", lang, amount_m=e["amount"])
        out["transaction"] = services.tx_out(tx)
    elif intent in ("stock_add", "stock_remove"):
        prod = db.get(Product, e["product_id"]) if e.get("product_id") else services.get_or_create_product(db, e["product_name"], e.get("unit") or "piece")
        tx = services.create_tx(db, type="stock_in" if intent == "stock_add" else "stock_out", product_id=prod.id,
                                quantity=e["quantity"], note="Voice se stock update", source="voice", raw_text=raw_text)
        db.refresh(prod)
        r = say_q("done_stock", lang, prod.stock, prod.unit, product=prod.name_hi if lang == "hi" and prod.name_hi else prod.name)
        out["transaction"] = services.tx_out(tx)
    elif intent == "reminder":
        due = parse_iso(e["due_at"]) if e.get("due_at") else None
        rem = Reminder(text=e["text"], due_at=due)
        db.add(rem)
        db.commit()
        db.refresh(rem)
        dt = datetime.fromisoformat(e["due_at"]).astimezone(IST) if e.get("due_at") else ist_now()
        r = say("done_reminder", lang, text=e["text"], when=when_label(dt, lang, ist_now()))
        out["reminder"] = services.reminder_out(rem)
    else:
        raise ValueError("Cannot execute " + intent)

    out.update(reply=r["text"], speech=r["speech"])
    if client_id:
        _DONE[client_id] = out
        while len(_DONE) > 500:
            _DONE.popitem(last=False)
    return out
