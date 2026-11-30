"""Reply templates in Hindi (hi), Hinglish (hn) and English (en).

say() returns both the text shown on screen and the text to be spoken. For speech, Hinglish uses the
Devanagari template so Indian TTS voices pronounce it naturally.
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict

LANGS = ("hi", "hn", "en")


def norm_lang(lang: str) -> str:
    return lang if lang in LANGS else "hn"


def _group(whole: int) -> str:
    s = str(whole)
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return ",".join(groups + [tail])


def inr_plain(x: float) -> str:
    x = round(float(x), 2)
    neg, x = x < 0, abs(x)
    whole = int(x)
    frac = round(x - whole, 2)
    s = _group(whole)
    if frac:
        s += f"{frac:.2f}"[1:]
    return ("-" if neg else "") + s


def money(v: float, lang: str, speech: bool = False) -> str:
    s = inr_plain(v)
    if speech:
        s = s.replace(",", "")
        return f"{s} रुपये" if lang in ("hi", "hn") else f"{s} rupees"
    return "₹" + s


_UNITS_HI = {"kg": "किलो", "g": "ग्राम", "litre": "लीटर", "ml": "मिली", "packet": "पैकेट", "piece": "पीस",
             "dozen": "दर्जन", "bag": "बोरी", "box": "डिब्बा", "bottle": "बोतल"}


def unit_label(unit: str, lang: str, speech: bool = False) -> str:
    if lang == "hi" or (speech and lang == "hn"):
        return _UNITS_HI.get(unit or "", unit or "")
    return unit or ""


def num(q: float) -> str:
    q = round(float(q), 3)
    return str(int(q)) if q == int(q) else f"{q:g}"


def qty_text(q: float, unit: str, lang: str, speech: bool = False) -> str:
    return f"{num(q)} {unit_label(unit, lang, speech)}".strip()


def when_label(dt: datetime, lang: str, now: datetime) -> str:
    diff = (dt.date() - now.date()).days
    h = dt.hour
    period = "subah" if h < 12 else "dopahar" if h < 16 else "shaam" if h < 20 else "raat"
    names = {
        "hi": ({0: "आज", 1: "कल", 2: "परसों"}, {"subah": "सुबह", "dopahar": "दोपहर", "shaam": "शाम", "raat": "रात"}, "बजे"),
        "hn": ({0: "Aaj", 1: "Kal", 2: "Parso"}, {"subah": "subah", "dopahar": "dopahar", "shaam": "shaam", "raat": "raat"}, "baje"),
        "en": ({0: "Today", 1: "Tomorrow", 2: "Day after tomorrow"}, {"subah": "morning", "dopahar": "afternoon", "shaam": "evening", "raat": "night"}, ""),
    }[lang]
    day = names[0].get(diff) or dt.strftime("%d %b")
    hh = dt.strftime("%I:%M").lstrip("0")
    if lang == "en":
        return f"{day} {names[1][period]}, {hh} {dt.strftime('%p')}"
    return f"{day} {names[1][period]} {hh} {names[2]}"


T: Dict[str, Dict[str, str]] = {
    # ---- confirmations
    "confirm_udhaar": {
        "hi": "{name} के खाते में {amount_m} उधार जोड़ दूँ?",
        "hn": "{name} ke account mein {amount_m} udhaar add kar doon?",
        "en": "Add {amount_m} credit to {name}'s account?"},
    "confirm_repayment": {
        "hi": "{name} ने {amount_m} चुकाए — दर्ज कर दूँ?",
        "hn": "{name} ne {amount_m} chuka diye — record kar doon?",
        "en": "Record {amount_m} received from {name}?"},
    "confirm_sale": {
        "hi": "{amount_m} की बिक्री दर्ज कर दूँ?",
        "hn": "{amount_m} ki bikri record kar doon?",
        "en": "Record a sale of {amount_m}?"},
    "confirm_expense": {
        "hi": "{amount_m} का खर्चा ({note}) लिख दूँ?",
        "hn": "{amount_m} ka kharcha ({note}) likh doon?",
        "en": "Record an expense of {amount_m} ({note})?"},
    "confirm_stock_add": {
        "hi": "{qty} {product} स्टॉक में जोड़ दूँ?",
        "hn": "{qty} {product} stock mein add kar doon?",
        "en": "Add {qty} {product} to stock?"},
    "confirm_stock_remove": {
        "hi": "{qty} {product} स्टॉक से घटा दूँ?",
        "hn": "{qty} {product} stock se kam kar doon?",
        "en": "Remove {qty} {product} from stock?"},
    "confirm_reminder": {
        "hi": "याद दिलाने के लिए नोट कर लूँ: \"{text}\" — {when}?",
        "hn": "Yaad dilane ke liye note kar loon: \"{text}\" — {when}?",
        "en": "Set a reminder: \"{text}\" — {when}?"},
    # ---- done
    "done_udhaar": {
        "hi": "हो गया! {name} का कुल उधार अब {bal_m} है।",
        "hn": "Done! {name} ka total udhaar ab {bal_m} hai.",
        "en": "Done! {name}'s total credit is now {bal_m}."},
    "done_repayment": {
        "hi": "हो गया! {name} का बाकी उधार अब {bal_m} है।",
        "hn": "Done! {name} ka baaki udhaar ab {bal_m} hai.",
        "en": "Done! {name} now owes {bal_m}."},
    "done_repayment_clear": {
        "hi": "हो गया! {name} का पूरा उधार चुक गया।",
        "hn": "Done! {name} ka poora udhaar chuk gaya.",
        "en": "Done! {name} has cleared all credit."},
    "done_sale": {
        "hi": "हो गया! {amount_m} की बिक्री लिख दी। आज की कुल बिक्री {total_m} है।",
        "hn": "Done! {amount_m} ki bikri likh di. Aaj ki total bikri {total_m} hai.",
        "en": "Done! Sale of {amount_m} recorded. Today's total sales: {total_m}."},
    "done_expense": {
        "hi": "हो गया! {amount_m} का खर्चा लिख दिया।",
        "hn": "Done! {amount_m} ka kharcha likh diya.",
        "en": "Done! Expense of {amount_m} recorded."},
    "done_stock": {
        "hi": "हो गया! {product} का स्टॉक अब {qty} है।",
        "hn": "Done! {product} ka stock ab {qty} hai.",
        "en": "Done! {product} stock is now {qty}."},
    "done_reminder": {
        "hi": "ठीक है, याद दिला दूँगा: {text} ({when})।",
        "hn": "Theek hai, yaad dila dunga: {text} ({when}).",
        "en": "Okay, I will remind you: {text} ({when})."},
    # ---- answers
    "balance_customer": {
        "hi": "{name} का {bal_m} उधार बाकी है।",
        "hn": "{name} ka {bal_m} udhaar baaki hai.",
        "en": "{name} owes {bal_m}."},
    "balance_clear": {
        "hi": "{name} का कोई उधार बाकी नहीं है।",
        "hn": "{name} ka koi udhaar baaki nahi hai.",
        "en": "{name} has no credit pending."},
    "balance_advance": {
        "hi": "{name} ने {bal_m} एडवांस दिया हुआ है।",
        "hn": "{name} ne {bal_m} advance diya hua hai.",
        "en": "{name} has paid {bal_m} in advance."},
    "balance_total": {
        "hi": "कुल {bal_m} उधार बाकी है, {n} लोगों का। सबसे ज़्यादा: {top}।",
        "hn": "Kul {bal_m} udhaar baaki hai, {n} logon ka. Sabse zyada: {top}.",
        "en": "Total credit pending is {bal_m} across {n} customers. Highest: {top}."},
    "balance_total_none": {
        "hi": "अभी किसी का उधार बाकी नहीं है।",
        "hn": "Abhi kisi ka udhaar baaki nahi hai.",
        "en": "No credit is pending right now."},
    "customer_not_found": {
        "hi": "{name} नाम का कोई ग्राहक नहीं मिला।",
        "hn": "{name} naam ka koi customer nahi mila.",
        "en": "I could not find a customer named {name}."},
    "sales_today": {
        "hi": "आज की कुल बिक्री {sales_m} हुई। इसमें {cash_m} नकद और {credit_m} उधार है।",
        "hn": "Aaj ki total bikri {sales_m} hui. Isme {cash_m} nakad aur {credit_m} udhaar hai.",
        "en": "Today's total sales are {sales_m}: {cash_m} cash and {credit_m} on credit."},
    "sales_yesterday": {
        "hi": "कल की कुल बिक्री {sales_m} थी। इसमें {cash_m} नकद और {credit_m} उधार था।",
        "hn": "Kal ki total bikri {sales_m} thi. Isme {cash_m} nakad aur {credit_m} udhaar tha.",
        "en": "Yesterday's total sales were {sales_m}: {cash_m} cash and {credit_m} on credit."},
    "sales_week": {
        "hi": "पिछले 7 दिनों की कुल बिक्री {sales_m} रही।",
        "hn": "Pichhle 7 din ki total bikri {sales_m} rahi.",
        "en": "Total sales for the last 7 days: {sales_m}."},
    "expense_today": {
        "hi": "आज का कुल खर्चा {exp_m} हुआ।",
        "hn": "Aaj ka total kharcha {exp_m} hua.",
        "en": "Today's total expenses: {exp_m}."},
    "expense_yesterday": {
        "hi": "कल का कुल खर्चा {exp_m} था।",
        "hn": "Kal ka total kharcha {exp_m} tha.",
        "en": "Yesterday's total expenses were {exp_m}."},
    "expense_week": {
        "hi": "पिछले 7 दिनों का कुल खर्चा {exp_m} रहा।",
        "hn": "Pichhle 7 din ka total kharcha {exp_m} raha.",
        "en": "Total expenses for the last 7 days: {exp_m}."},
    "low_stock_list": {
        "hi": "ये चीज़ें कम हैं: {items}।",
        "hn": "Ye cheezein kam hain: {items}.",
        "en": "These items are running low: {items}."},
    "low_stock_none": {
        "hi": "सब कुछ स्टॉक में ठीक है।",
        "hn": "Sab kuch stock mein theek hai.",
        "en": "All items are well stocked."},
    "stock_level": {
        "hi": "{product} का स्टॉक {qty} है।",
        "hn": "{product} ka stock {qty} hai.",
        "en": "{product} stock is {qty}."},
    "summary_daily": {
        "hi": "आज की बिक्री {sales_m}, नकद आया {cash_in_m}, खर्चा {exp_m}। कुल उधार बाकी {udhaar_m}।",
        "hn": "Aaj ki bikri {sales_m}, nakad aaya {cash_in_m}, kharcha {exp_m}. Kul udhaar baaki {udhaar_m}.",
        "en": "Today: sales {sales_m}, cash in {cash_in_m}, expenses {exp_m}. Total credit pending {udhaar_m}."},
    "summary_weekly": {
        "hi": "इस हफ़्ते की बिक्री {sales_m}, नकद आया {cash_in_m}, खर्चा {exp_m}। कुल उधार बाकी {udhaar_m}।",
        "hn": "Is hafte ki bikri {sales_m}, nakad aaya {cash_in_m}, kharcha {exp_m}. Kul udhaar baaki {udhaar_m}.",
        "en": "This week: sales {sales_m}, cash in {cash_in_m}, expenses {exp_m}. Total credit pending {udhaar_m}."},
    "reminders_list": {
        "hi": "आपके {n} रिमाइंडर हैं: {items}।",
        "hn": "Aapke {n} reminder hain: {items}.",
        "en": "You have {n} reminders: {items}."},
    "reminders_none": {
        "hi": "कोई रिमाइंडर बाकी नहीं है।",
        "hn": "Koi reminder baaki nahi hai.",
        "en": "You have no pending reminders."},
    # ---- follow-up questions
    "ask_amount": {
        "hi": "कितना पैसा जोड़ना है? कृपया रकम दोबारा बोलिए।",
        "hn": "Kitna paisa add karna hai? Kripya amount dobara boliye.",
        "en": "How much money? Please say the amount again."},
    "ask_customer": {
        "hi": "किसका नाम है? कृपया ग्राहक का नाम बोलिए।",
        "hn": "Kiska naam hai? Kripya customer ka naam boliye.",
        "en": "Whose account is it? Please say the customer's name."},
    "ask_customer_choice": {
        "hi": "कौन से ग्राहक? {names}? कृपया नाम बोलिए।",
        "hn": "Kaun se customer? {names}? Kripya naam boliye.",
        "en": "Which customer: {names}? Please say the name."},
    "ask_quantity": {
        "hi": "कितनी मात्रा? कृपया दोबारा बोलिए।",
        "hn": "Kitni quantity? Kripya dobara boliye.",
        "en": "How much quantity? Please say it again."},
    "ask_product": {
        "hi": "कौन सा सामान? कृपया सामान का नाम बोलिए।",
        "hn": "Kaunsa saaman? Kripya item ka naam boliye.",
        "en": "Which item? Please say the item name."},
    "ask_text": {
        "hi": "क्या याद दिलाना है? कृपया बोलिए।",
        "hn": "Kya yaad dilana hai? Kripya boliye.",
        "en": "What should I remind you about? Please say it."},
    # ---- misc
    "cancelled": {
        "hi": "ठीक है, रद्द कर दिया। कुछ सेव नहीं हुआ।",
        "hn": "Theek hai, cancel kar diya. Kuch save nahi hua.",
        "en": "Okay, cancelled. Nothing was saved."},
    "unclear": {
        "hi": "माफ़ कीजिए, समझ नहीं आया। कृपया दोबारा बोलिए या लिखकर बताइए।",
        "hn": "Maaf kijiye, samajh nahi aaya. Kripya dobara boliye ya type karke likhiye.",
        "en": "Sorry, I did not understand. Please say it again or type it."},
    "nothing_pending": {
        "hi": "अभी कुछ पूछा नहीं गया है। आप बताइए, मैं क्या करूँ?",
        "hn": "Abhi koi cheez confirm karne ko nahi hai. Aap bataiye, kya karun?",
        "en": "There is nothing waiting for confirmation. Tell me what to do."},
    "already_saved": {
        "hi": "यह पहले ही सेव हो चुका है।",
        "hn": "Ye pehle hi save ho chuka hai.",
        "en": "That was already saved."},
    # ---- warnings
    "warn_exceeds": {
        "hi": "ध्यान दें: {name} का उधार सिर्फ़ {bal_m} है।",
        "hn": "Dhyan dein: {name} ka udhaar sirf {bal_m} hai.",
        "en": "Note: {name} only owes {bal_m}."},
    "warn_new_customer": {
        "hi": "{name} नया ग्राहक है, नया खाता बनेगा।",
        "hn": "{name} naya customer hai, naya khata banega.",
        "en": "{name} is a new customer; a new account will be created."},
    "warn_new_product": {
        "hi": "{name} नया सामान है, सूची में जुड़ जाएगा।",
        "hn": "{name} naya item hai, list mein add ho jayega.",
        "en": "{name} is a new item and will be added to your list."},
    "warn_low_stock": {
        "hi": "स्टॉक में सिर्फ़ {qty} है।",
        "hn": "Stock mein sirf {qty} hai.",
        "en": "Only {qty} in stock."},
}


def _render(key: str, lang: str, speech: bool, kw: dict) -> str:
    tl = ("hi" if lang in ("hi", "hn") else "en") if speech else lang
    tpl = T[key][tl]
    out = {}
    for k, v in kw.items():
        out[k] = money(v, lang, speech) if k.endswith("_m") else v
    return tpl.format(**out)


def say(key: str, lang: str, **kw) -> dict:
    lang = norm_lang(lang)
    return {"text": _render(key, lang, False, kw), "speech": _render(key, lang, True, kw)}


def say_q(key: str, lang: str, qty: float, unit: str, **kw) -> dict:
    """Like say(), but formats {qty} differently for screen and speech (unit names)."""
    lang = norm_lang(lang)
    t = _render(key, lang, False, {**kw, "qty": qty_text(qty, unit, lang, False)})
    s = _render(key, lang, True, {**kw, "qty": qty_text(qty, unit, lang, True)})
    return {"text": t, "speech": s}
