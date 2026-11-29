# Implementation status (checked 2026-11-28)

| Area | Status |
|---|---|
| Frontend typecheck / lint / production build | IMPLEMENTED AND VERIFIED (0 errors; `npm run build` ok) |
| App shell, routing, onboarding, dashboard, transactions, customers, customer detail, reports, settings | IMPLEMENTED, not browser-tested |
| Live HTTP client is the only mode; scripted preview client and mocks removed | IMPLEMENTED AND VERIFIED (build) |
| Mic: echo cancellation, noise suppression, AGC; real MIME type/extension | IMPLEMENTED, not tested with a real microphone |
| `audio_url` preserved and played; browser TTS used only as labelled fallback | IMPLEMENTED, not tested |
| Backend finance engine (paise, idempotency, allocations, repeat customers) | IMPLEMENTED AND VERIFIED (8 pytest passing) |
| Dashboard / transactions / customers / reports endpoints from DB | IMPLEMENTED AND VERIFIED (pytest + live uvicorn smoke) |
| Conversation state machine (rule-based parser, text_hint only) | PARTIALLY IMPLEMENTED |
| Sarvam STT / TTS, LLM intent engine | NOT IMPLEMENTED (audio upload returns `stt_not_configured`) |
| Auth, business isolation (BIZ=1 hardcoded), Alembic, request-ID idempotency | NOT IMPLEMENTED |
| Edit/reverse transactions, inventory, reminders, offline queue, Tamil/Kannada | NOT IMPLEMENTED |
| Playwright / Vitest, deployment | NOT IMPLEMENTED |

Run: `cd backend && pip install -r requirements.txt && uvicorn app.main:app --port 8000`; then `npm ci && npm run dev`.
