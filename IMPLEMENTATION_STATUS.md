# Implementation status

Legend: **VERIFIED** = executed in the build sandbox. **NOT LOCALLY VERIFIED** = code complete, needs your machine/keys. **PARTIAL**, **NOT IMPLEMENTED**.

| Area | Status |
|---|---|
| Backend tests (73, isolated DB per test, provider calls mocked *inside tests only*) | VERIFIED (`73 passed`) |
| Frontend `typecheck`, `lint`, `build` | VERIFIED (0 errors) |
| Sarvam STT (`/speech-to-text`, saaras:v4) | NOT LOCALLY VERIFIED (sandbox cannot reach api.sarvam.ai) |
| Sarvam TTS (`/text-to-speech`, bulbul:v4-flash) | NOT LOCALLY VERIFIED |
| Groq intent extraction (JSON mode + Pydantic + bounded retry + rule fallback) | NOT LOCALLY VERIFIED. `GROQ_MODEL` has no default: you must choose one (not verified against live model list) |
| Real microphone capture / audio playback in a browser | NOT LOCALLY VERIFIED |
| Conversation: slot filling, corrections that invalidate confirmation, negation-safe confirm, request-ID replay, expiry | VERIFIED (pytest) |
| Edit expense / reverse sale, expense, payment by voice and REST | VERIFIED (pytest); UI has Reverse button only (no edit UI) |
| Localized templates en/hi/te/ta/kn | IMPLEMENTED; hi/te/ta/kn wording needs native-speaker review |
| Voice navigation + language switching (`ui_action`) | IMPLEMENTED (backend VERIFIED; frontend NOT LOCALLY VERIFIED) |
| Provider readiness (`/ready`) from real calls | VERIFIED (pytest with mocks) |
| In-place SQLite schema upgrade preserving rows | VERIFIED (pytest) |
| Verification scripts (`backend/scripts/*`) | NOT LOCALLY VERIFIED against live providers; offline behaviour smoke-tested |
| Voice-based onboarding | NOT IMPLEMENTED (onboarding is tap/type) |
| Authentication, per-business isolation (business id is fixed to 1) | NOT IMPLEMENTED |
| Inventory, low-stock, payment reminders | NOT IMPLEMENTED |
| Offline draft queue (IndexedDB) | NOT IMPLEMENTED (the app shows an offline banner and never fakes a save) |
| Alembic | NOT ADOPTED: replaced by an idempotent startup upgrade (`db._upgrade`); fine for SQLite prototype |
| Customer create/PATCH endpoints, settings endpoints, Vitest, Playwright, deployment config | NOT IMPLEMENTED |
| Duplicate customer names | Prevented by a unique (business, normalized name) constraint, so there is no disambiguation flow |
