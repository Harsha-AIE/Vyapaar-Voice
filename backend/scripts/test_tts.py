"""Synthesize speech with Sarvam.  Usage: python scripts/test_tts.py "text" --language hi [--out out.mp3]"""
import argparse, asyncio, pathlib
from _common import fail
from app.services import text_to_speech
from app.services.errors import ProviderError

ap = argparse.ArgumentParser(); ap.add_argument("text"); ap.add_argument("--language", default="en", choices=["en", "hi", "te", "ta", "kn"]); ap.add_argument("--out")
a = ap.parse_args()
try: r = asyncio.run(text_to_speech.synthesize(a.text, a.language))
except ProviderError as e: fail(f"{e.kind}: {e.message}")
out = pathlib.Path(a.out or ("output." + ("mp3" if r.mime == "audio/mpeg" else "wav"))); out.write_bytes(r.audio)
print(f"saved {out} ({len(r.audio)} bytes, {r.mime})")
