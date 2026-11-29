"""Deterministic fallback parser (en / hi-romanized / te). Used when the LLM is unavailable.
Returns None for amounts it is unsure of; it never guesses."""
import re
from dataclasses import dataclass, field

_DIG = str.maketrans("०१२३४५६७८९౦౧౨౩౪౫౬౭౮౯", "01234567890123456789")
_WORDS = {"hundred": 100, "thousand": 1000, "sau": 100, "hazaar": 1000, "hazar": 1000, "lakh": 100000,
          "వంద": 100, "వెయ్యి": 1000, "లక్ష": 100000}
CONFIRM = {"yes", "yeah", "yep", "ok", "okay", "haan", "han", "ha", "sahi", "avunu", "అవును", "हाँ", "हां", "ठीक"}
CANCEL = {"no", "cancel", "nahi", "nahin", "vaddu", "వద్దు", "కాదు", "नहीं", "रद्द"}
SALE = ("bought", "purchased", "liya", "khareeda", "tisukunnadu", "తీసుకున్నాడు", "కొన్నాడు", "लिया", "खरीदा")
EXPENSE = ("spent", "kharch", "kharcha", "ఖర్చు", "खर्च")
SUMMARY = ("how much business", "total sales", "business today", "aaj ka", "ఈరోజు వ్యాపారం", "आज")
REPEAT = ("came back", "returning", "repeat", "wapas", "తిరిగి", "वापस")
NAME_STOP = {"i", "the", "how", "a", "an", "my", "today", "spent", "bought", "paid", "record", "has", "is"}

@dataclass
class Parsed:
    intent: str
    customer: str | None = None
    amount_paise: int | None = None
    received_paise: int | None = None
    description: str | None = None
    period: str = "day"
    flags: list[str] = field(default_factory=list)

def numbers(text: str) -> list[int]:
    t = text.translate(_DIG).lower().replace(",", "")
    out = []
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(lakh|hazaar|hazar|thousand|hundred|sau|లక్ష|వెయ్యి|వంద)?", t):
        v = float(m.group(1)) * (_WORDS.get(m.group(2), 1))
        out.append(int(round(v * 100)))
    return out

def _customer(text: str) -> str | None:
    m = re.match(r"\s*(?:record\s+(?:a\s+)?(?:sale\s+)?(?:to|for)\s+)?([^\W\d_]+(?:\s[^\W\d_]+)?)", text, re.U)
    if not m: return None
    w = m.group(1).split()
    if w[0].casefold() in NAME_STOP: return None
    return w[0]  # first token only: avoids swallowing verbs like "ne"/"bought"

def parse(text: str) -> Parsed:
    t = text.strip(); low = t.casefold()
    words = set(re.findall(r"[\w']+", low, re.U))
    nums = numbers(t)
    if len(words) <= 3 and words & CANCEL: return Parsed("CANCEL")
    if len(words) <= 3 and words & CONFIRM: return Parsed("CONFIRM")
    if any(k in low for k in REPEAT): return Parsed("GET_REPEAT_CUSTOMERS", period="week" if "week" in low or "hafte" in low else "day")
    if any(k in low for k in SUMMARY): return Parsed("GET_DAILY_SUMMARY")
    if any(k in low for k in EXPENSE) and nums:
        desc = re.sub(r"(?i)\b(i|spent|on|buying|rupees?|rs|for)\b|[\d,₹]+", " ", t).split()
        return Parsed("RECORD_EXPENSE", amount_paise=nums[0], description=" ".join(desc) or None)
    if "remaining" in low or "baaki" in low or "balance" in low:
        if "paid" in low or "pay" in low or "diya" in low:
            return Parsed("RECORD_PAYMENT", customer=_customer(t), amount_paise=nums[0] if nums else None)
    if any(k in low for k in SALE):
        cust = _customer(t); amt = nums[0] if nums else None; rec = nums[1] if len(nums) > 1 else None
        g = re.search(r"(groceries|vegetables|samaan|సరుకులు|सामान|rice|oil)", low)
        flags = ["amount_missing"] if amt is None else []
        return Parsed("RECORD_SALE", customer=cust, amount_paise=amt, received_paise=rec, description=g.group(1) if g else None, flags=flags)
    return Parsed("UNKNOWN")
