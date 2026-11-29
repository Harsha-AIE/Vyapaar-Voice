"""Checks configuration and makes real calls to Groq (GET /models) and Sarvam (one tiny TTS request).
Usage (from backend/):  python scripts/check_providers.py [--audio sample.wav]
Exit code 0 only if every configured check passed. Keys are never printed."""
import argparse, asyncio
from _common import get_settings
from app.services import groq_client, speech_to_text, text_to_speech
from app.services.errors import ProviderError

async def main(audio: str | None) -> int:
    s = get_settings(); bad = 0
    print("Configuration:")
    for name, ok in [("SARVAM_API_KEY", bool(s.sarvam_api_key)), ("GROQ_API_KEY", bool(s.groq_api_key)), ("GROQ_MODEL", bool(s.groq_model))]:
        print(f"  {name}: {'set' if ok else 'MISSING'}"); bad += not ok
    print(f"  SARVAM_STT_MODEL={s.sarvam_stt_model}  SARVAM_TTS_MODEL={s.sarvam_tts_model}  speaker={'(API default)' if not s.sarvam_tts_speaker else s.sarvam_tts_speaker}")
    async def step(label, coro):
        nonlocal bad
        try: out = await coro; print(f"  OK   {label}" + (f" -> {out}" if out else ""))
        except ProviderError as e: bad += 1; print(f"  FAIL {label}: {e.kind} {e.message}")
    print("Live checks:")
    if s.groq_api_key: await step("Groq credentials + model listed", groq_client.verify())
    if s.sarvam_api_key:
        async def tts(): r = await text_to_speech.synthesize("Hello", "en"); return f"{len(r.audio)} bytes {r.mime}"
        await step("Sarvam text-to-speech", tts())
        if audio:
            async def stt():
                import mimetypes, pathlib
                p = pathlib.Path(audio); r = await speech_to_text.transcribe(p.read_bytes(), p.name, mimetypes.guess_type(p.name)[0] or "audio/wav"); return repr(r.text)
            await step("Sarvam speech-to-text", stt())
        else: print("  (pass --audio file to also verify speech-to-text)")
    print("RESULT:", "all checks passed" if not bad else f"{bad} problem(s)")
    return 1 if bad else 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--audio"); raise SystemExit(asyncio.run(main(ap.parse_args().audio)))
