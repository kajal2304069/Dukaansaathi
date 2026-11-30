"""Rule-based intent + entity extraction for Hindi (Devanagari), Hinglish and English.

Pipeline: transliterate Devanagari -> Roman, normalise spelling variants, find numbers
(digits or Hindi/English number words), match customers/products with fuzzy matching
(accent / spelling tolerant), then decide the intent from keyword sets.
"""
from __future__ import annotations

import difflib
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from .timeutil import IST

# =============================================================== transliteration
_CONS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh",
    "ञ": "n", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d",
    "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r",
    "ल": "l", "व": "v", "श": "sh", "ष": "sh", "स": "s", "ह": "h",
    "क़": "q", "ख़": "kh", "ग़": "g", "ज़": "z", "ड़": "r", "ढ़": "rh", "फ़": "f",
}
_NUKTA = {"क": "q", "ख": "kh", "ग": "g", "ज": "z", "ड": "r", "ढ": "rh", "फ": "f"}
_VOWELS = {"अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ए": "e", "ऐ": "ai",
           "ओ": "o", "औ": "au", "ऑ": "o", "ऋ": "ri"}
_MATRAS = {"ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "े": "e", "ै": "ai", "ो": "o",
           "ौ": "au", "ॉ": "o", "ृ": "ri"}
_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_VIRAMA, _NUKTA_MARK = "्", "़"


def _is_dev(ch: str) -> bool:
    return "ऀ" <= ch <= "ॿ"


def translit(s: str) -> str:
    """Devanagari -> rough Roman. Latin text passes through unchanged."""
    s = s.translate(_DIGITS)
    out: List[str] = []
    n, i = len(s), 0
    while i < n:
        ch = s[i]
        if ch in _CONS:
            roman, j = _CONS[ch], i + 1
            if j < n and s[j] == _NUKTA_MARK:
                roman = _NUKTA.get(ch, roman)
                j += 1
            nxt = s[j] if j < n else ""
            if nxt in _MATRAS:
                out.append(roman + _MATRAS[nxt])
                j += 1
            elif nxt == _VIRAMA:
                out.append(roman)
                j += 1
            elif j >= n or not _is_dev(nxt):
                out.append(roman)  # word-final schwa deletion
            else:
                out.append(roman + "a")
            i = j
            continue
        if ch in _VOWELS:
            out.append(_VOWELS[ch])
        elif ch in ("ं", "ँ"):
            out.append("n")
        elif ch == "ः":
            out.append("h")
        elif ch in (_NUKTA_MARK, _VIRAMA, "ऽ", "।"):
            out.append(" " if ch == "।" else "")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def light(w: str) -> str:
    """Light normalisation for keyword matching (spelling variants collapse)."""
    w = w.lower()
    if w[:1].isdigit():
        return w  # never touch numbers ("500" must stay "500")
    for a, b in (("aa", "a"), ("ee", "i"), ("ii", "i"), ("oo", "u"), ("uu", "u")):
        w = w.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", w)


def heavy(w: str) -> str:
    """Aggressive normalisation for fuzzy name matching (accent / pronunciation tolerant)."""
    w = light(translit(w).lower())
    w = w.replace("ph", "f").replace("w", "v").replace("z", "j").replace("q", "k")
    w = w.replace("e", "i").replace("o", "u")
    return re.sub(r"(.)\1+", r"\1", w)


def _skel(w: str) -> str:
    return (w[:1] + re.sub(r"[aeiou]", "", w[1:])) if w else w


def sim(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    ra = difflib.SequenceMatcher(None, a, b).ratio()
    rs = difflib.SequenceMatcher(None, _skel(a), _skel(b)).ratio()
    return 0.65 * ra + 0.35 * rs


def _S(*words: str) -> set:
    return {light(w) for w in words}


# =============================================================== vocabulary
NUM: Dict[str, float] = {}


def _n(v, *words):
    for w in words:
        NUM[light(w)] = v


_n(0.5, "aadha", "adha", "half", "aadhi", "adhi")
_n(1.5, "dedh", "derh")
_n(2.5, "dhai", "dhaai")
_n(1.25, "savva")
_n(1, "ek", "one", "aik")
_n(2, "do", "two")
_n(3, "teen", "three", "tin")
_n(4, "char", "chaar", "four")
_n(5, "paanch", "panch", "five", "paach")
_n(6, "chhe", "chhah", "chheh", "che", "six", "chhai")
_n(7, "saat", "sat", "seven")
_n(8, "aath", "ath", "eight")
_n(9, "nau", "nine")
_n(10, "das", "ten", "dus")
_n(11, "gyarah", "eleven", "gyaarah")
_n(12, "barah", "twelve", "baarah")
_n(13, "terah", "thirteen")
_n(14, "chaudah", "fourteen")
_n(15, "pandrah", "fifteen", "pandra")
_n(16, "solah", "sixteen", "sola")
_n(17, "satrah", "seventeen")
_n(18, "atharah", "eighteen")
_n(19, "unnis", "nineteen", "unnees")
_n(20, "bees", "twenty", "bis")
_n(25, "pachis", "pachchis", "pacchis")
_n(30, "tees", "thirty", "tis")
_n(40, "chalis", "forty", "chaalis")
_n(50, "pachas", "fifty", "pachaas")
_n(60, "saath", "sixty", "sath")
_n(70, "sattar", "seventy")
_n(80, "assi", "eighty")
_n(90, "nabbe", "ninety")
WEAK = _S("do", "ek", "sath", "saath")  # also ordinary words -> only a number next to a unit/multiplier
MULT: Dict[str, int] = {}
for _w, _v in (("sau", 100), ("hundred", 100), ("hazaar", 1000), ("hazar", 1000), ("hajar", 1000),
               ("hajaar", 1000), ("thousand", 1000), ("lakh", 100000), ("lac", 100000), ("lakhs", 100000)):
    MULT[light(_w)] = _v

UNIT: Dict[str, str] = {}
for _u, _ws in {
    "kg": ["kilo", "kg", "kgs", "kilogram", "kilos", "kilogramme"],
    "g": ["gram", "gm", "grams", "gms", "gramme"],
    "litre": ["litre", "liter", "ltr", "litres", "liters", "l"],
    "ml": ["ml"],
    "packet": ["packet", "pack", "packets", "pkt", "paket"],
    "piece": ["piece", "pieces", "pcs", "pc", "nag"],
    "dozen": ["dozen", "darjan", "darzan"],
    "bag": ["bori", "bag", "bags", "bora"],
    "box": ["dabba", "box", "dibba", "boxes"],
    "bottle": ["bottle", "botal", "bottles"],
}.items():
    for _w in _ws:
        UNIT[light(_w)] = _u

CURRENCY = _S("rupaye", "rupaiye", "rupya", "rupiya", "rupee", "rupees", "rupay", "rs", "inr", "paise", "paisa", "rupia", "ru", "rupe")

UDHAAR_W = _S("udhaar", "udhar", "udhari", "uddhar", "credit", "khata", "khaata", "loan", "borrowed", "borrow", "uthaar", "udaar")
REPAY_W = _S("chuka", "chukaya", "chukaye", "chukae", "chuke", "chukta", "chukti", "chukai", "chuki", "chukata", "wapas", "vapas",
             "lauta", "lautaya", "jama", "jamaa", "paid", "repaid", "repay", "repayment", "returned", "bhara", "bhare", "cleared",
             "settled", "payment", "pay", "paying")
GIVE_W = _S("diye", "diya", "di", "de", "dediye", "dedo", "do", "dena", "dijiye")
TAKE_W = _S("liye", "liya", "le", "lia", "lene", "lena", "took", "taken", "leke", "gaya", "gayi")
SALE_W = _S("bikri", "bika", "biki", "becha", "bechi", "beche", "bech", "bechna", "sale", "sales", "sold", "sell", "bikay", "bikre", "bikra")
EXP_W = _S("kharcha", "kharch", "kharche", "expense", "expenses", "bill", "kiraya", "rent", "bijli", "salary", "tankhwah", "tankha",
           "majduri", "petrol", "spent", "spend", "purchase", "kharida", "kharide", "khareeda", "kharid", "bought", "bhada", "cost")
STOCK_W = _S("stock", "stok", "maal", "saman", "samaan", "godown", "inventory")
ADD_W = _S("add", "jodo", "jodna", "jod", "badhao", "badhana", "dalo", "dalna", "aaya", "aya", "aayi", "aai", "received", "mila", "mili",
           "mangwaya", "mangaya", "arrived", "plus", "increase", "bharo", "aye", "aae")
REMOVE_W = _S("ghatao", "ghatana", "hatao", "hatana", "nikalo", "nikalna", "kharab", "kharaab", "expired", "wastage", "damaged",
              "remove", "minus", "decrease", "kam")
LOW_W = _S("kam", "low", "khatam", "khtm", "short", "khatm")
QUERY_W = _S("kitna", "kitne", "kitni", "how", "much", "many", "batao", "bata", "btao", "dikhao", "dikha", "show", "tell", "check", "what",
             "whats", "kya", "kaun", "konse", "kaunse", "list", "sunao", "suna", "kiska")
BAL_W = _S("balance", "baki", "baaki", "bacha", "bachi", "bache", "due", "owe", "owes", "hisab", "hisaab", "outstanding", "pending", "bakaya")
STRONG_SUM = _S("summary", "report", "saransh", "khulasa", "overview")
WEEK_W = _S("hafta", "hafte", "haftawar", "weekly", "week", "saptah", "haftey")
TOTAL_W = _S("kul", "total", "sabka", "sab", "sabhi", "all", "everyone", "overall", "sabko", "sabse", "zyada", "jyada", "kiska",
             "kiske", "kitnon", "customers", "customer", "logon", "log", "saare", "sare")
REMIND_W = _S("yaad", "remind", "reminder", "reminders", "alarm", "yaaad")
YES_W = _S("haan", "han", "ha", "haa", "ji", "jee", "yes", "yeah", "yep", "ok", "okay", "theek", "thik", "sahi", "confirm", "bilkul",
           "sure", "correct", "right", "haanji", "hanji", "kijiye", "kardo", "karo", "kar", "done", "yup", "bas", "save")
NO_W = _S("nahi", "nahin", "nhi", "no", "nope", "cancel", "mat", "ruko", "rukiye", "galat", "wrong", "band", "chhodo", "rehne", "stop", "nai")
FILLER = _S("hai", "hain", "ji", "aap", "bhai", "sir", "madam", "please", "plz", "bilkul", "kar", "do", "dijiye", "dijie", "karna",
            "kijiye", "hi", "to", "the", "it", "is", "that", "this", "correct", "wala", "wali", "ye", "yeh", "mera", "meri", "sab", "kuch", "aur")
_FUNC = _S("ne", "ko", "ka", "ki", "ke", "se", "mein", "me", "mai", "main", "par", "pe", "ya", "aaj", "kal", "parso", "abhi", "hua", "hui",
           "hue", "tha", "thi", "the", "bhi", "sirf", "phir", "naya", "nayi", "new", "customer", "graahak", "grahak", "gaahak", "kiski",
           "kisne", "kisko", "for", "from", "to", "of", "and", "or", "my", "today", "tomorrow", "yesterday", "kitna", "hum", "mujhe",
           "mere", "hamare", "hamara", "uska", "uski", "unka", "unki", "kal", "is", "iss", "us", "uss", "wo", "woh", "pichle", "agle")
STOPNAME = (UDHAAR_W | REPAY_W | GIVE_W | TAKE_W | SALE_W | EXP_W | STOCK_W | ADD_W | REMOVE_W | LOW_W | QUERY_W | BAL_W | STRONG_SUM
            | WEEK_W | TOTAL_W | REMIND_W | YES_W | NO_W | FILLER | _FUNC | CURRENCY | set(UNIT) | set(NUM) | set(MULT))


# =============================================================== numbers
def _is_digit_tok(t: str) -> bool:
    return bool(re.fullmatch(r"\d+(?:\.\d+)?", t))


def extract_numbers(lt: List[str]) -> List[dict]:
    n = len(lt)

    def val(j: int) -> Optional[float]:
        t = lt[j]
        if _is_digit_tok(t):
            return float(t)
        v = NUM.get(t)
        if v is None:
            return None
        if t in WEAK:
            nxt = lt[j + 1] if j + 1 < n else ""
            if nxt not in MULT and nxt not in UNIT and nxt not in CURRENCY:
                return None
        return v

    res, i = [], 0
    while i < n:
        if val(i) is None and lt[i] not in MULT:
            i += 1
            continue
        start, total, cur, prev_digit, j = i, 0.0, 0.0, False, i
        while j < n:
            t = lt[j]
            m = MULT.get(t)
            if m:
                if m == 100:
                    cur = (cur or 1) * 100
                else:
                    total += (cur or 1) * m
                    cur = 0.0
            else:
                v = val(j)
                if v is None:
                    break
                isd = _is_digit_tok(t)
                if j > start and (isd or prev_digit):
                    break
                cur += v
                prev_digit = isd
            j += 1
        res.append({"value": total + cur, "start": start, "end": j})
        i = j
    return res


def classify_numbers(lt: List[str], nums: List[dict]) -> List[dict]:
    for n in nums:
        nxt = lt[n["end"]] if n["end"] < len(lt) else ""
        prv = lt[n["start"] - 1] if n["start"] > 0 else ""
        n["kind"], n["unit"] = "none", None
        if nxt in UNIT:
            n["kind"], n["unit"] = "quantity", UNIT[nxt]
        elif nxt in CURRENCY or prv in CURRENCY:
            n["kind"] = "amount"
    return nums


def amount_from(nums: List[dict]) -> Optional[float]:
    tagged = [n for n in nums if n["kind"] == "amount"]
    if tagged:
        return tagged[0]["value"]
    un = [n for n in nums if n["kind"] == "none"]
    if un:
        return max(un, key=lambda n: n["value"])["value"]
    return None


def quantity_from(nums: List[dict]) -> Optional[dict]:
    tagged = [n for n in nums if n["kind"] == "quantity"]
    if tagged:
        return tagged[0]
    un = [n for n in nums if n["kind"] == "none"]
    return un[0] if un else None


def convert_qty(qty: float, spoken: Optional[str], product_unit: Optional[str]):
    """Convert a spoken quantity (e.g. 500 g) into the product's own unit (e.g. kg)."""
    if not spoken or not product_unit or spoken == product_unit:
        return qty
    table = {("g", "kg"): 0.001, ("kg", "g"): 1000, ("ml", "litre"): 0.001, ("litre", "ml"): 1000, ("dozen", "piece"): 12}
    return round(qty * table.get((spoken, product_unit), 1), 3)


# =============================================================== matching
def normalize(text: str) -> str:
    t = translit(text).lower().replace("₹", " rs ")
    t = re.sub(r"(?<=\d),(?=\d{3})", "", t)
    t = re.sub(r"[^\w\s\.]", " ", t)
    return re.sub(r"(?<!\d)\.|\.(?!\d)", " ", t)


def _aliases(p: dict) -> List[str]:
    names = [p.get("name") or "", p.get("name_hi") or ""] + (p.get("aliases") or "").split(",")
    out = []
    for a in names:
        a = re.sub(r"\(.*?\)", "", a).strip()
        if a:
            out.append(heavy(a.replace(" ", "")))
    return [a for a in dict.fromkeys(out) if len(a) >= 3]


def match_product(toks: List[str], lt: List[str], products: List[dict]):
    best = (0.0, None, set())
    for n in (1, 2):
        for i in range(len(toks) - n + 1):
            seg = toks[i:i + n]
            if any(not s.isalpha() for s in seg):
                continue
            if n == 1 and lt[i] in STOPNAME:
                continue
            key = heavy("".join(seg))
            if len(key) < 3:
                continue
            for p in products:
                for ak in _aliases(p):
                    s = 1.0 if key == ak else (sim(key, ak) if min(len(key), len(ak)) >= 4 else 0.0)
                    if s > best[0] or (s == best[0] and n == 2 and best[1] is not None):
                        best = (s, p, set(range(i, i + n)))
    return (best[1], best[2]) if best[0] >= 0.88 else (None, set())


def match_customer(toks: List[str], lt: List[str], customers: List[dict], skip: set):
    """-> {'status': matched|uncertain|none, 'data': customer|list, 'idx': int}"""
    scores: Dict[int, dict] = {}
    for i, (t, l) in enumerate(zip(toks, lt)):
        if i in skip or not t.isalpha() or len(t) < 3 or l in STOPNAME:
            continue
        ht = heavy(t)
        for c in customers:
            for part in c["name"].split():
                if len(part) < 3:
                    continue
                s = sim(ht, heavy(part))
                rec = scores.setdefault(c["id"], {"best": 0.0, "idx": i, "c": c, "parts": set()})
                if s >= 0.85:
                    rec["parts"].add(part.lower())
                if s > rec["best"]:
                    rec["best"], rec["idx"] = s, i
    if not scores:
        return {"status": "none", "data": None, "idx": None}
    ranked = sorted(scores.values(), key=lambda r: (-len(r["parts"]), -r["best"]))
    top = ranked[0]
    if top["best"] >= 0.85:
        ties = [r for r in ranked if r["best"] >= 0.85 and len(r["parts"]) == len(top["parts"]) and r["best"] >= top["best"] - 0.05]
        if len(ties) > 1:
            return {"status": "uncertain", "data": [r["c"] for r in ties][:3], "idx": top["idx"]}
        return {"status": "matched", "data": top["c"], "idx": top["idx"]}
    close = [r["c"] for r in ranked if r["best"] >= 0.62][:3]
    if close:
        return {"status": "uncertain", "data": close, "idx": top["idx"]}
    return {"status": "none", "data": None, "idx": None}


def fallback_name(toks: List[str], lt: List[str], skip: set, nums: List[dict]) -> Optional[str]:
    num_idx = {i for n in nums for i in range(n["start"], n["end"])}

    def ok(i: int) -> bool:
        return 0 <= i < len(toks) and toks[i].isalpha() and lt[i] not in STOPNAME and i not in skip and i not in num_idx and len(toks[i]) >= 3

    for i, t in enumerate(lt):
        if t in ("ne", "ko", "ka", "ki", "ke", "se") and i > 0 and ok(i - 1):
            return toks[i - 1].title()
    for i, t in enumerate(lt):
        if t in ("for", "from", "to") and ok(i + 1):
            return toks[i + 1].title()
        if t in ("took", "paid", "borrowed", "owes", "owe", "gave") and ok(i - 1):
            return toks[i - 1].title()
    for i in range(len(toks)):
        if ok(i):
            return toks[i].title()
    return None


def name_from_text(text: str) -> Optional[str]:
    toks = re.findall(r"[a-z]+", normalize(text))
    words = [t.title() for t in toks if light(t) not in STOPNAME and len(t) >= 2]
    return " ".join(words[:3]) or None


# =============================================================== time (reminders)
_WEEKDAYS = {}
for _i, _ws in enumerate([("somvar", "monday", "mon"), ("mangalvar", "tuesday", "tue"), ("budhvar", "wednesday", "wed"),
                          ("guruvar", "virvar", "thursday", "thu"), ("shukravar", "friday", "fri"), ("shanivar", "saturday", "sat"),
                          ("ravivar", "itvar", "sunday", "sun")]):
    for _w in _ws:
        _WEEKDAYS[light(_w)] = _i
_PERIOD = {light(w): h for w, h in (("subah", 9), ("savere", 9), ("morning", 9), ("dopahar", 13), ("afternoon", 13), ("shaam", 18), ("sham", 18),
                                    ("evening", 18), ("raat", 20), ("night", 20))}
_PERIOD_KIND = {light(w): k for w, k in (("subah", "am"), ("savere", "am"), ("morning", "am"), ("dopahar", "noon"), ("afternoon", "noon"),
                                         ("shaam", "pm"), ("sham", "pm"), ("evening", "pm"), ("raat", "pm"), ("night", "pm"))}
_TIME_STOP = set(_PERIOD) | _S("aaj", "today", "kal", "tomorrow", "parso", "parson", "parsu", "baje", "baj", "bje", "at", "am", "pm",
                               "agle", "next", "hafte", "hafta", "week", "on") | set(_WEEKDAYS)


_D_TODAY, _D_TOM, _D_PARSO = _S("aaj", "today"), _S("kal", "tomorrow", "tmrw"), _S("parso", "parson", "parsu")


def parse_when(lt: List[str], now: datetime):
    """-> (datetime IST, consumed token indexes). Defaults to tomorrow 9:00 when nothing is said."""
    day_off, hour, minute, consumed = None, None, 0, set()
    period = None
    for i, t in enumerate(lt):
        if t in _D_TODAY:
            day_off = 0
        elif t in _D_TOM:
            day_off = 1
        elif t in _D_PARSO:
            day_off = 2
        elif t in _WEEKDAYS:
            diff = (_WEEKDAYS[t] - now.weekday()) % 7 or 7
            day_off = diff
        elif t in ("agle", "next") and i + 1 < len(lt) and lt[i + 1] in ("hafte", "hafta", "week"):
            day_off = 7
            if hour is None:
                hour = 9
        if t in _PERIOD:
            period = t
        if t in ("baje", "baj", "bje", "am", "pm"):
            j = i - 1
            if j >= 0 and re.fullmatch(r"\d{1,2}(\.\d+)?", lt[j]):
                hv = float(lt[j])
                hour, minute = int(hv), int(round((hv % 1) * 60))
                consumed.add(j)
            elif j >= 0 and NUM.get(lt[j]) and NUM[lt[j]] <= 12:
                hour = int(NUM[lt[j]])
                consumed.add(j)
            if t == "pm" and hour is not None and hour < 12:
                hour += 12
            if t == "am" and hour == 12:
                hour = 0
        if t in _TIME_STOP or t in _PERIOD:
            consumed.add(i)
    if hour is not None and period and "pm" not in lt and "am" not in lt:
        kind = _PERIOD_KIND[period]
        if kind in ("pm",) and hour < 12:
            hour += 12
        elif kind == "noon" and hour < 6:
            hour += 12
    elif hour is not None and not period and not ({"am", "pm"} & set(lt)) and 1 <= hour <= 6:
        hour += 12
    if hour is None and period:
        hour = _PERIOD[period]
    base = now.replace(second=0, microsecond=0)
    if day_off is None:
        if hour is not None:
            cand = base.replace(hour=hour % 24, minute=minute)
            dt = cand if cand > base else cand + timedelta(days=1)
        else:
            dt = (base + timedelta(days=1)).replace(hour=9, minute=0)
    else:
        if hour is None:
            hour = 9 if day_off > 0 else max(base.hour + 1, 18 if base.hour < 17 else base.hour + 1)
        dt = (base + timedelta(days=day_off)).replace(hour=min(hour, 23), minute=minute)
    return dt, consumed


_REMIND_STOP = _S("yaad", "dilana", "dilao", "dila", "dena", "dilaye", "dilayen", "remind", "reminder", "reminders", "me", "mujhe", "set",
                  "kar", "karo", "kardo", "liye", "for", "please", "plz", "note", "add", "create", "mere", "a", "the", "hai", "do", "to")


def clean_words(text: str, stop: set) -> List[str]:
    out = []
    for w in text.split():
        w2 = re.sub(r"[.,!?;:\"'()\[\]{}।]", "", w)
        if not w2:
            continue
        nt = light(translit(w2).lower())
        if nt in stop or _is_digit_tok(nt):
            continue
        out.append(w2)
    return out


_NOTE_STOP = _S("kharcha", "kharch", "kharche", "expense", "expenses", "spent", "spend", "ka", "ki", "ke", "ko", "ne", "diya", "diye",
                "di", "hua", "hui", "hai", "tha", "aaj", "kal", "likh", "likho", "karo", "kar", "do", "for", "on", "of", "the", "a",
                "mein", "me", "likhna", "record", "add") | CURRENCY


# =============================================================== main parser
def parse(text: str, customers: List[dict], products: List[dict], now: Optional[datetime] = None) -> dict:
    now = now or datetime.now(IST)
    norm = normalize(text)
    toks = re.findall(r"\d+(?:\.\d+)?|[a-z]+", norm)
    lt = [light(t) for t in toks]
    S = set(lt)
    nums = classify_numbers(lt, extract_numbers(lt))
    res = {"intent": "unknown", "entities": {}, "numbers": nums, "tokens": lt, "match": {"customer": {"status": "none"}, "product": None}}
    if not toks:
        return res
    has_num = bool(nums)

    # ---- yes / no
    if len(toks) <= 6 and lt[0] in NO_W:
        res["intent"] = "no"
        return res
    if len(toks) <= 5 and S <= (YES_W | FILLER) and S & YES_W:
        res["intent"] = "yes"
        return res

    prod, prod_idx = match_product(toks, lt, products)
    cust = match_customer(toks, lt, customers, prod_idx)
    res["match"] = {"customer": cust, "product": prod}
    ents: dict = {}

    def add_customer(allow_fallback=True):
        if cust["status"] == "matched":
            ents.update(customer_id=cust["data"]["id"], customer_name=cust["data"]["name"])
        elif cust["status"] == "uncertain":
            ents["customer_options"] = [c["name"] for c in cust["data"]]
        elif allow_fallback:
            nm = fallback_name(toks, lt, prod_idx, nums)
            if nm:
                ents.update(customer_name=nm, new_customer=True)

    def add_product_qty():
        if prod:
            ents.update(product_id=prod["id"], product_name=prod["name"])
        q = quantity_from([n for n in nums if n["kind"] == "quantity"]) if any(n["kind"] == "quantity" for n in nums) else None
        if q:
            ents["quantity"], ents["spoken_unit"] = q["value"], q["unit"]

    def done(intent):
        res["intent"], res["entities"] = intent, ents
        return res

    # ---- reminders
    if S & REMIND_W:
        dt, used = parse_when(lt, now)
        rest = clean_words(text, _REMIND_STOP | _TIME_STOP | set(_PERIOD) | (CURRENCY & set()))
        # drop time numbers (e.g. "5 baje")
        rest = [w for w in rest if light(translit(w).lower()) not in _TIME_STOP]
        if not rest and not has_num and (S & (QUERY_W | _S("dikhao", "list", "show"))):
            return done("reminders_list")
        ents.update(text=" ".join(rest).strip().capitalize() or None, due_at=dt.isoformat())
        return done("reminder")

    # ---- summary
    if (S & STRONG_SUM) or ("hisab" in S and cust["status"] != "matched" and not has_num):
        ents["period"] = "weekly" if S & WEEK_W else "daily"
        return done("summary")

    # ---- low stock
    if not has_num and ((S & LOW_W and S & STOCK_W) or (S & _S("khatam", "khtm", "low") and not prod)):
        return done("low_stock")

    strong_money = bool(S & (UDHAAR_W | SALE_W | REPAY_W))
    # ---- stock add / remove
    if has_num and (S & STOCK_W or (prod and (S & ADD_W or S & REMOVE_W))) and not strong_money:
        add_product_qty()
        if "quantity" not in ents:
            q = quantity_from(nums)
            if q:
                ents["quantity"], ents["spoken_unit"] = q["value"], q.get("unit")
        remove = bool(S & REMOVE_W) and not (S & ADD_W)
        if not prod:
            nm = [t.title() for i, t in enumerate(toks) if t.isalpha() and lt[i] not in STOPNAME and len(t) >= 3]
            if nm:
                ents.update(product_name=nm[-1], new_product=True)
        return done("stock_remove" if remove else "stock_add")

    qwords = bool(S & (QUERY_W | BAL_W))
    # ---- stock level query ("chawal kitna bacha hai")
    if prod and not has_num and not (S & (UDHAAR_W | REPAY_W | SALE_W | TAKE_W)) and (S & STOCK_W or qwords):
        ents.update(product_id=prod["id"], product_name=prod["name"])
        return done("stock_query")
    # ---- explicit repayment
    if S & REPAY_W:
        add_customer()
        ents["amount"] = amount_from(nums)
        return done("repayment")

    # ---- balance queries (no number)
    if not has_num and (qwords or (S & UDHAAR_W)) and not (S & (TAKE_W | GIVE_W)) and (S & UDHAAR_W or S & BAL_W or cust["status"] == "matched"):
        if cust["status"] == "matched":
            add_customer()
            return done("balance_customer")
        if cust["status"] == "uncertain":
            add_customer()
            return done("balance_customer")
        if S & TOTAL_W:
            return done("balance_total")
        nm = fallback_name(toks, lt, prod_idx, nums)
        if nm:
            ents.update(customer_name=nm, new_customer=True)
            return done("balance_customer")
        return done("balance_total")

    # ---- sales / expense totals (no number)
    if not has_num and S & SALE_W:
        ents["day"] = "week" if S & WEEK_W else ("yesterday" if "kal" in S else "today")
        return done("today_sales")
    if not has_num and S & EXP_W and (qwords or S & TOTAL_W):
        ents["day"] = "week" if S & WEEK_W else ("yesterday" if "kal" in S else "today")
        return done("today_expense")

    # ---- stock level query
    if prod and not has_num and (S & STOCK_W or qwords):
        ents.update(product_id=prod["id"], product_name=prod["name"])
        return done("stock_query")

    # ---- udhaar (credit given)
    if S & UDHAAR_W:
        add_customer()
        add_product_qty()
        ents["amount"] = amount_from([n for n in nums if n["kind"] != "quantity"]) if nums else None
        return done("udhaar")

    # ---- expense
    if S & EXP_W:
        ents["amount"] = amount_from(nums)
        words = clean_words(text, _NOTE_STOP)
        ents["note"] = " ".join(words).capitalize() if words else "Kharcha"
        return done("expense")

    # ---- cash sale
    if S & SALE_W:
        add_product_qty()
        ents["amount"] = amount_from([n for n in nums if n["kind"] != "quantity"]) if nums else None
        return done("sale")

    # ---- "<name> ne 500 diye" => payment received;  "<name> ne 500 liye" => udhaar
    if "ne" in S and S & GIVE_W and has_num and cust["status"] != "none" or ("ne" in S and S & GIVE_W and has_num):
        add_customer()
        ents["amount"] = amount_from(nums)
        return done("repayment")
    if S & TAKE_W and has_num and ("ne" in S or cust["status"] == "matched"):
        add_customer()
        add_product_qty()
        ents["amount"] = amount_from([n for n in nums if n["kind"] != "quantity"]) if nums else None
        return done("udhaar")
    return res
