"""Deterministic rule-based parser (fallback + safety gate for CONFIRM/CANCEL). Never guesses amounts."""
import re
from dataclasses import dataclass, field as dc_field
from decimal import Decimal

_DIG = str.maketrans("०१२३४५६७८९౦౧౨౩౪౫౬౭౮౯௦௧௨௩௪௫௬௭௮௯೦೧೨೩೪೫೬೭೮೯", "0123456789" * 4)
_MULT = {"hundred": 100, "thousand": 1000, "lakh": 100000, "sau": 100, "hazaar": 1000, "hazar": 1000, "వంద": 100, "వెయ్యి": 1000, "లక్ష": 100000}
CONFIRM = {"yes", "yeah", "yep", "ok", "okay", "haan", "han", "ha", "haa", "sahi", "theek", "thik", "avunu", "avnu", "అవును", "సరే", "हाँ", "हां", "ठीक", "सही",
           "ஆம்", "ஆமாம்", "சரி", "ಹೌದು", "ಸರಿ", "ಹೌದ್ರಿ"}
CANCEL = {"no", "nope", "cancel", "nahi", "nahin", "nai", "vaddu", "వద్దు", "కాదు", "లేదు", "नहीं", "नही", "रद्द", "मत", "வேண்டாம்", "இல்லை", "ಬೇಡ", "ಇಲ್ಲ",
          "not", "dont", "don't", "never", "stop", "wrong"}
SALE = ("bought", "purchased", "liya", "khareeda", "tisukunnadu", "తీసుకున్నాడు", "కొన్నాడు", "लिया", "खरीदा")
EXPENSE = ("spent", "kharch", "kharcha", "selavu", "ఖర్చు", "खर्च", "செலவு", "ಖರ್ಚು")
SUMMARY = ("how much business", "total sales", "business today", "aaj ka", "ఈరోజు వ్యాపారం", "आज")
REPEAT = ("came back", "returning", "repeat", "wapas", "తిరిగి", "वापस")
CHANGE = ("change", "make it", "correct", "instead", "badlo", "badal", "maaru", "మార్చు", "बदल")
NAME_STOP = {"i", "the", "how", "a", "an", "my", "today", "spent", "bought", "paid", "record", "has", "is", "what", "who", "change", "make", "it", "no", "yes"}

@dataclass
class Parsed:
    intent: str
    customer: str | None = None
    amount_paise: int | None = None
    received_paise: int | None = None
    old_paise: int | None = None
    description: str | None = None
    period: str = "day"
    field: str | None = None          # for pending-sale corrections: "total" | "received" | None (ambiguous)
    target_type: str | None = None
    date_hint: str | None = None
    target: str | None = None         # screen name
    lang: str | None = None
    flags: list[str] = dc_field(default_factory=list)

def tokens(text: str) -> list[str]:
    # split on whitespace, not \w: Indic combining marks are not \w and would shred words
    return [t for t in (w.strip(".,!?;:।\"'()[]") for w in text.casefold().split()) if t]

def numbers(text: str) -> list[int]:
    """Digit-based amounts (incl. Indic digits and lakh/hazaar/sau) as exact integer paise."""
    t = text.translate(_DIG).casefold().replace(",", "")
    out = []
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(lakh|hazaar|hazar|thousand|hundred|sau|లక్ష|వెయ్యి|వంద)?", t):
        out.append(int((Decimal(m.group(1)) * _MULT.get(m.group(2), 1) * 100).to_integral_value()))
    return out

def is_confirm(text: str) -> bool:
    w = tokens(text)
    return 0 < len(w) <= 3 and not (set(w) & CANCEL) and bool(set(w) & CONFIRM)

def is_cancel(text: str) -> bool:
    w = tokens(text)
    return 0 < len(w) <= 4 and bool(set(w) & CANCEL) and not numbers(text)

def customer_token(text: str) -> str | None:
    w = text.replace(",", " ").split()
    if w and w[0].casefold() in ("record", "add") :
        w = [x for x in w if x.casefold() not in ("record", "add", "a", "sale", "payment", "to", "for", "from")]
    if not w: return None
    t = w[0].strip(".,!?;:।")
    if t.casefold() in NAME_STOP or any(c.isdigit() for c in t) or not any(c.isalpha() for c in t): return None
    return t

def parse(text: str) -> Parsed:
    t = text.strip(); low = t.casefold(); nums = numbers(t)
    if is_cancel(t): return Parsed("CANCEL")
    if is_confirm(t): return Parsed("CONFIRM")
    if any(k in low for k in REPEAT): return Parsed("GET_REPEAT_CUSTOMERS", period="week" if ("week" in low or "hafte" in low) else "week")
    if any(k in low for k in SUMMARY): return Parsed("GET_DAILY_SUMMARY", period="day")
    if any(k in low for k in CHANGE) and nums:
        fld = "received" if re.search(r"\b(paid|pay|received|payment)\b", low) else None
        return Parsed("CORRECT_PENDING", amount_paise=nums[0], field=fld)
    if any(k in low for k in EXPENSE) and nums:
        desc = re.sub(r"(?i)\b(i|spent|on|buying|rupees?|rs|for|today)\b|[\d,₹]+", " ", t).split()
        return Parsed("RECORD_EXPENSE", amount_paise=nums[0], description=" ".join(desc) or None)
    if ("remaining" in low or "baaki" in low or "balance" in low) and re.search(r"\b(paid|pay|diya)\b", low):
        return Parsed("RECORD_PAYMENT", customer=customer_token(t), amount_paise=nums[0] if nums else None)
    if any(k in low for k in SALE):
        g = re.search(r"(groceries|vegetables|samaan|సరుకులు|सामान|rice|oil)", low)
        return Parsed("RECORD_SALE", customer=customer_token(t), amount_paise=nums[0] if nums else None,
                      received_paise=nums[1] if len(nums) > 1 else None, description=g.group(1) if g else None)
    return Parsed("UNKNOWN")
