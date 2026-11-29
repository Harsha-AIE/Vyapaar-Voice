"""Send one sentence to Groq and print the validated intent.  Usage: python scripts/test_groq.py "Ramesh bought groceries worth 800 and paid 500" [--language en]"""
import argparse, asyncio, json
from dataclasses import asdict
from _common import fail
from app.services import intent_engine

ap = argparse.ArgumentParser(); ap.add_argument("text"); ap.add_argument("--language", default="en"); a = ap.parse_args()
u = asyncio.run(intent_engine.understand(a.text, a.language, None))
print(json.dumps({"source": u.source, "fallback_reason": u.note, "parsed": asdict(u.parsed)}, indent=2, ensure_ascii=False))
if u.source != "groq": fail(f"Groq was not used ({u.note}); output above came from the rule parser", 2)
