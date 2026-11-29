# Testing
Executed in the build sandbox: `cd backend && python -m pytest -q` -> 73 passed; `npm run typecheck`, `npm run lint`, `npm run build` -> clean.
NOT executed (needs you): live Sarvam/Groq calls, real microphone, browser playback, mobile layout, Docker/deploy. No Vitest/Playwright tests exist yet, so `npm run test` is not defined.
Your commands (PowerShell, from `backend`): `python -m pytest -v` | `python scripts\check_providers.py [--audio sample.wav]` | `python scripts\test_stt.py rec.webm` | `python scripts\test_tts.py "नमस्ते" --language hi` | `python scripts\test_groq.py "Ramesh bought groceries worth 800 and paid 500"` | `python scripts\test_voice_pipeline.py --audio rec.webm --confirm` (uses a throwaway DB).
