"""Transcribe a local audio file with Sarvam.  Usage: python scripts/test_stt.py recording.webm [--language te]"""
import argparse, asyncio, mimetypes, pathlib
from _common import fail
from app.services import speech_to_text
from app.services.errors import ProviderError

ap = argparse.ArgumentParser(); ap.add_argument("file"); ap.add_argument("--language", choices=["en", "hi", "te", "ta", "kn"]); a = ap.parse_args()
p = pathlib.Path(a.file)
if not p.is_file(): fail(f"file not found: {p}")
ctype = {".webm": "audio/webm", ".m4a": "audio/mp4", ".ogg": "audio/ogg"}.get(p.suffix.lower()) or mimetypes.guess_type(p.name)[0] or "audio/wav"
try: r = asyncio.run(speech_to_text.transcribe(p.read_bytes(), p.name, ctype, a.language))
except ProviderError as e: fail(f"{e.kind}: {e.message}")
print(f"language={r.language}\ntranscript={r.text}")
