# API contract (implemented, `/api/v1`)
Money in responses is rupees (number, derived from integer paise). No authentication yet (single local business).

| Method & path | Notes |
|---|---|
| GET `/health` | `{status, database}`; 503 if DB down |
| GET `/ready?verify=false` | `{database, speech_to_text, text_to_speech, llm}` each `{status}`: `not_configured`, `configured_unverified`, `verified`, `auth_failed`, `unreachable`, `unavailable`. Statuses come from real calls; `verify=true` pings Groq `GET /models` |
| GET `/dashboard` | today's sales/received/expenses/`recordedCashSurplus`/outstanding, `returningCustomers` (this week), recent `transactions`, `customers`, 7-day `weekly` |
| GET `/transactions` | sales, expenses, subsequent customer payments; reversed records excluded |
| PATCH `/transactions/{type:id}` | body `{amount}`; expenses only; 400 otherwise |
| POST `/transactions/{type:id}/reverse` | soft reversal + audit log; 409 if not allowed (e.g. sale with later payments, already reversed) |
| GET `/customers`, `/customers/{id}` | balances computed from records; detail transactions filtered by customer id |
| GET `/reports/summary?kind=day\|week\|month` | Asia/Kolkata boundaries |
| POST `/voice/sessions?language=` | `{session_id}` |
| POST `/voice/sessions/{id}/turn` | multipart: `request_id` (required, idempotency), `language`, exactly one of `audio` (file), `text_hint` (dev/test only), `control` (`confirm`/`cancel`/`correct`) |
| GET `/audio/{id}` | generated speech, in memory, expires in 10 min |
| POST `/speech/transcribe` (multipart `audio`) · POST `/speech/synthesize` (`{text, language}`) | direct provider access; synthesize never touches records |

Turn response: `session_id, turn_id, state, transcript, detected_language, intent, assistant_text, requires_confirmation, transaction_preview, committed_transaction_id, audio_url, error` plus `input_source` (`stt`/`text_hint`/`control`), `understanding` (`groq`/`rules`), `understanding_note` (why rules were used), `speech_source` (`sarvam`/null), `tts_error`, `ui_action` (`navigate`/`language`).
Error codes in `error`: `stt_not_configured, stt_bad_audio, stt_auth, stt_rate_limited, stt_timeout, stt_unreachable, stt_empty, stt_failed, session_expired`. A repeated `(session, request_id)` replays the stored response and never re-executes; failed STT turns are not stored, so the same id can be retried.
