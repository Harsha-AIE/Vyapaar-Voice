# VyaparVoice: Your Voice. Your Business.
Voice-first bookkeeping for Indian small businesses: speak a sale, expense or customer payment; the app transcribes (Sarvam), understands (Groq), asks for confirmation, saves to SQLite with deterministic paise arithmetic, and answers in your language (en, hi, te, ta, kn). See `IMPLEMENTATION_STATUS.md` for what is and is not verified.

## Update an existing working project (Windows PowerShell)
1. Back up: `Copy-Item backend\vyaparvoice.db backend\vyaparvoice.backup.db` (path may differ; the DB is created relative to where uvicorn runs).
2. Unzip `VyaparVoice_Final.zip` to a temp folder and copy over `src\`, `backend\app\`, `backend\tests\`, `backend\scripts\`, `backend\requirements.txt`, `backend\.env.example`, `.env.example`, `.gitignore`, docs and `.agent\`. **Do not** overwrite or delete your `.env` files, `backend\.venv`, `node_modules`, or the `.db` file. The DB is upgraded in place at startup (adds `voided_at` columns and a turn-log table; no rows are touched).
3. Backend: `cd backend; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt` (no FFmpeg needed: Sarvam accepts WebM/Ogg/MP4 directly).
4. Keys: put them in `backend\.env` or your existing project-root `.env` (both are read):
   `SARVAM_API_KEY=...`, `GROQ_API_KEY=...`, `GROQ_MODEL=<a non-OpenAI model from https://console.groq.com/docs/models>`. Leave `SARVAM_TTS_SPEAKER` blank to use Sarvam's default voice, or set it (or `SARVAM_TTS_SPEAKER_HI` etc.). Defaults: `SARVAM_STT_MODEL=saaras:v4`, `SARVAM_TTS_MODEL=bulbul:v4-flash`.
5. Verify providers: `python scripts\check_providers.py` then `python scripts\test_groq.py "Ramesh bought groceries worth 800 and paid 500"`.
6. Run: `uvicorn app.main:app --reload --port 8000` and in another terminal at the project root `npm ci; npm run dev` -> http://localhost:5173 (Vite proxies `/api`).
7. Tests: `python -m pytest -v` (backend). Frontend: `npm run typecheck; npm run lint; npm run build`.

## Try it
"Ramesh bought groceries worth 800 and paid 500" -> hear the confirmation -> "yes". Then "I spent 400 rupees on vegetables", "Ramesh paid 300 rupees", "How much business did I do today?", "How many customers came back this week?". Say "no, change it to 400" before confirming to correct a pending entry.

## Troubleshooting
`stt_not_configured` / `not_configured` in Settings: key or `GROQ_MODEL` missing in the env actually loaded. `auth_failed`: key rejected. Uses rules mode: Groq unavailable (see `understanding_note`). No spoken reply: TTS failed; text still shown and the browser voice is labelled as fallback. Microphone needs `localhost` or HTTPS.
## Privacy / limits
Audio and transcripts are sent to Sarvam; transcripts to Groq. Recordings are not stored; generated speech is held in memory for 10 minutes. Single local business, no login. See `IMPLEMENTATION_STATUS.md`.
