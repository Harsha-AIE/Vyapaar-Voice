"""Deterministic rule-based parser (fallback + safety gate for CONFIRM/CANCEL). Never guesses amounts."""
import re
from dataclasses import dataclass, field as dc_field
from decimal import Decimal
from .units import to_milli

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
NAME_STOP = {"i", "the", "how", "a", "an", "my", "today", "spent", "bought", "paid", "record", "has", "is", "what", "who", "change", "make", "it", "no", "yes", "customer"}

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
    product: str | None = None
    qty_milli: int | None = None
    unit: str | None = None          # base unit of qty_milli
    items: list | None = None        # [{name, qty_milli, unit}]
    business: str | None = None
    unit_price_paise: int | None = None
    query_kind: str | None = None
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

LANG_WORDS = {"english": "en", "hindi": "hi", "telugu": "te", "tamil": "ta", "kannada": "kn", "हिन्दी": "hi", "हिंदी": "hi", "अंग्रेज़ी": "en", "अंग्रेजी": "en",
              "इंग्लिश": "en", "తెలుగు": "te", "ఇంగ్లీష్": "en", "தமிழ்": "ta", "ஆங்கிலம்": "en", "ಕನ್ನಡ": "kn", "ಇಂಗ್ಲಿಷ್": "en"}
_QTY = re.compile(r"(\d+(?:\.\d+)?)\s*(kilograms?|kilos?|kgs?|grams?|gms?|g|litres?|liters?|ml|l|pieces?|pcs?|dozen|packets?|packs?)\b", re.I)

def parse_quantity(text: str):
    """(milli-units, base unit, span) for the first '<number> <unit>' in text, else None."""
    m = _QTY.search(text.translate(_DIG).replace(",", ""))
    if not m: return None
    unit = m.group(2).casefold(); unit = {"kgs": "kg", "gm": "g", "gms": "g", "kilogram": "kg"}.get(unit, unit)
    r = to_milli(m.group(1), unit)
    return (r[0], r[1], m.span()) if r else None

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
    if len(tokens(t)) <= 4:
        for w in tokens(t):
            if w in LANG_WORDS: return Parsed("CHANGE_LANGUAGE", lang=LANG_WORDS[w])
    q = parse_quantity(t)
    # Keyless, deliberately bounded English commands. Complex speech is handled by Groq.
    # Explicit catalogue bill syntax for the no-key demo. Every line is required.
    bill = re.fullmatch(r"(bill|sell)\s*:\s*(.+)", low)
    if bill:
        lines=[]
        for part in re.split(r",|\band\b", bill[2]):
            m=re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(kg|kilos?|g|l|ml|pieces?|packets?)\s+(?:of\s+)?([a-z][a-z ]*)[.]?",part)
            if not m: return Parsed("UNKNOWN")
            qty=to_milli(m[1],m[2])
            if not qty: return Parsed("UNKNOWN")
            lines.append(dict(name=m[3].strip(),qty_milli=qty[0],unit=qty[1]))
        return Parsed("GET_PRICE" if bill[1]=="bill" else "RECORD_SALE",items=lines)
    if re.fullmatch(r"(?:who owes me|outstanding (?:customers|credit)|show debtors)[?.]?",low): return Parsed("BUSINESS_QUERY",query_kind="outstanding")
    if re.fullmatch(r"(?:what is my stock worth|stock value|inventory value)[?.]?",low): return Parsed("BUSINESS_QUERY",query_kind="stock_value")
    priceq = re.fullmatch(r"(?:how much (?:is|does)|price of|cost of)\s+(?:(\d+(?:\.\d+)?)\s+(kg|g|l|ml|piece|pieces|packet|packets)\s+(?:of\s+)?)?([a-z][a-z ]*?)(?:\s+cost)?[?.]?",low)
    if priceq:
        qty=to_milli(priceq[1],priceq[2]) if priceq[1] else None
        if priceq[1] and not qty: return Parsed("UNKNOWN")
        return Parsed("GET_PRICE",product=priceq[3].strip(),qty_milli=qty[0] if qty else None,unit=qty[1] if qty else None)
    setp = re.fullmatch(r"set (?:the )?(?:selling )?price of (.+?) to (\d+(?:\.\d+)?)\s*(?:rs|rupees?)?(?:\s*(?:/|per )\s*(kg|l|piece|packet))?[.]?",low)
    if setp: return Parsed("SET_PRICE",product=setp[1],unit_price_paise=numbers(setp[2])[0],unit=setp[3])
    if re.match(r"^(?:i|we) (?:bought|purchased)\b",low) and len(list(_QTY.finditer(low))) > 1:
        chunks=re.split(r",|\band\b",re.sub(r"^(?:i|we) (?:bought|purchased)(?: to fill stock with)?\s+", "", low))
        lines=[]
        for c in chunks:
            m=re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(kg|kilos?|g|l|ml|pieces?|packets?)\s+(?:of\s+)?([a-z][a-z ]*?)\s*(?:[-–:]|at|for)\s*(\d+(?:\.\d+)?)\s*(?:rs|rupees?)?\s*(?:(?:/|per\s+)(kg|l|piece|packet))?\s*[.]?",c)
            if not m: return Parsed("UNKNOWN")
            qty=to_milli(m[1],m[2]); rate=numbers(m[4])[0]
            if not qty or (m[5] and m[5]!=qty[1]): return Parsed("UNKNOWN")
            lines.append(dict(name=m[3].strip(),qty_milli=qty[0],unit=qty[1],unit_price_paise=rate if m[5] else None,line_paise=None if m[5] else rate))
        return Parsed("STOCK_BATCH",items=lines)
    if re.match(r"\s*(i|we)\s+(have\s+)?(bought|purchased|got|ordered)\b", low) and q:
        rest = t.translate(_DIG).replace(",", "")[:q[2][0]] + " " + t.translate(_DIG).replace(",", "")[q[2][1]:]
        prod = re.search(r"(?:of\s+)?([a-zA-Z][a-zA-Z ]{1,30}?)\s+(?:for|at|worth)\b", t[q[2][1]:], re.I)
        cost = numbers(rest)
        if re.search(r"(?:/|per\s+)(?:kg|kilo|litre|l|piece|packet)\b",low) and prod and cost:
            return Parsed("STOCK_BATCH",items=[dict(name=prod.group(1).strip(),qty_milli=q[0],unit=q[1],unit_price_paise=cost[-1])])
        return Parsed("STOCK_PURCHASE", product=prod.group(1).strip() if prod else None, qty_milli=q[0], unit=q[1], amount_paise=cost[-1] if cost else None)
    if re.search(r"\b(low stock|running low|running out|out of stock)\b", low): return Parsed("GET_LOW_STOCK")
    mm = re.search(r"how much ([a-zA-Z][a-zA-Z ]{1,30}?)(?: do i have| is left| left| in stock)\b", low)
    if mm: return Parsed("GET_INVENTORY", product=mm.group(1).strip())
    inventory_queries = (
        # English
        "my stock",
        "inventory",
        "stock summary",
        "show stock",
        "what stock do i have",

        # Telugu
        "నా దగ్గర ఏ స్టాక్ ఉంది",
        "నా దగ్గర ఎంత స్టాక్ ఉంది",
        "నా దగ్గర ఏమున్నాయి",
        "స్టాక్ చూపించు",
        "స్టాక్ వివరాలు",
        "నా స్టాక్",
        "ఏ సరుకులు ఉన్నాయి",
        "naa daggara ye stock undi",
        "na daggara em stock undi",

        # Hindi
        "मेरे पास क्या स्टॉक है",
        "स्टॉक दिखाओ",
        "कितना स्टॉक है",

        # Tamil
        "என்னிடம் என்ன ஸ்டாக் உள்ளது",
        "ஸ்டாக் காட்டு",
        "என்ன இருப்பு உள்ளது",

        # Kannada
        "ನನ್ನ ಬಳಿ ಯಾವ ಸ್ಟಾಕ್ ಇದೆ",
        "ಸ್ಟಾಕ್ ತೋರಿಸು",
    )

    if any(phrase in low for phrase in inventory_queries):
        return Parsed("GET_INVENTORY")
    rm = re.search(r"\bremind(?:er)?\b(?:\s+(?:to|for|about))?\s+(\S+)", t, re.I)
    if rm and rm.group(1).casefold() not in NAME_STOP | {"me", "him", "her", "them"}:
        return Parsed("PREPARE_REMINDER", customer=rm.group(1).strip(".,!?;:"))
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
        if len(list(_QTY.finditer(low))) > 1: return Parsed("UNKNOWN")  # never silently drop lines in fallback
        g = re.search(r"(groceries|vegetables|samaan|సరుకులు|सामान|rice|oil)", low)
        items = None
        if q:  # '2 kilos of rice for 100': the quantity is not an amount; the named product becomes a tracked item
            flat = t.translate(_DIG).replace(",", "")
            nums = numbers(flat[:q[2][0]] + " " + flat[q[2][1]:])
            pm = re.search(r"(?:of\s+)?([a-zA-Z][a-zA-Z ]{1,30}?)(?:\s+(?:for|at|worth|and|total|paid)\b|$)", flat[q[2][1]:].lstrip(), re.I)
            if pm: items = [{"name": pm.group(1).strip(), "qty_milli": q[0], "unit": q[1]}]
        return Parsed("RECORD_SALE", customer=customer_token(t), amount_paise=nums[0] if nums else None,
                      received_paise=nums[1] if len(nums) > 1 else (0 if re.search(r"\b(?:on credit|unpaid|paid nothing|no payment)\b",low) else None), description=g.group(1) if g else None, items=items, flags=["payment_unclear"] if re.search(r"\b(?:paid|payment|credit|balance|remaining)\b",low) and len(nums)<2 and not re.search(r"\b(?:on credit|unpaid|paid nothing|no payment)\b",low) else [])
    return Parsed("UNKNOWN")
