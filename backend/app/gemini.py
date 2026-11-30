"""Optional Gemini fallback for sentences the rule-based parser could not understand.

Only used when GEMINI_API_KEY is set. Gemini returns *structured data only*; everything still goes
through the same confirmation card, so nothing is ever saved without the shopkeeper saying yes.
"""
from __future__ import annotations

import json
from typing import List, Optional

import httpx

from .config import settings

INTENTS = ["udhaar", "repayment", "sale", "expense", "stock_add", "stock_remove", "reminder", "balance_customer",
           "balance_total", "today_sales", "low_stock", "stock_query", "summary", "unknown"]


def enabled() -> bool:
    return bool(settings.GEMINI_API_KEY)


def parse(text: str, customers: List[dict], products: List[dict]) -> Optional[dict]:
    if not enabled():
        return None
    prompt = (
        "You extract structured data from a shopkeeper's spoken sentence (Hindi, Hinglish or English) for a kirana "
        "store ledger. udhaar = customer takes goods on credit; repayment = customer pays back credit; sale = cash sale; "
        "expense = shop spending; stock_add / stock_remove = inventory change. Reply ONLY with JSON: "
        '{"intent": one of ' + json.dumps(INTENTS) + ', "customer_name": string|null, "amount": number|null, '
        '"product_name": string|null, "quantity": number|null, "unit": string|null, "note": string|null, '
        '"reminder_text": string|null, "period": "daily"|"weekly"|null}. Never guess a missing number; use null.\n'
        f"Known customers: {[c['name'] for c in customers]}\nKnown products: {[p['name'] for p in products]}\n"
        f"Sentence: {text}"
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
    try:
        r = httpx.post(
            url,
            params={"key": settings.GEMINI_API_KEY},
            json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0}},
            timeout=12,
        )
        r.raise_for_status()
        raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        data = json.loads(raw)
        if data.get("intent") not in INTENTS or data.get("intent") == "unknown":
            return None
        return data
    except Exception:
        return None
