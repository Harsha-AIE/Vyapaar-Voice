# API contract (`/api/v1`)
All endpoints except `/health`, `/ready`, `/auth/*`, `/onboarding/*` and public onboarding audio require `Authorization: Bearer <token>`. The business is taken from the token only. Rupee values in responses are numbers derived from integer paise. Errors: `{detail: string | [{msg}] | {error,message}}` with 400/401/404/409/422/429/5xx.

**System** `GET /health` · `GET /ready[?verify=true]` -> `{database, speech_to_text, text_to_speech, llm}` each `{status}` in `not_configured | configured_unverified | verified | auth_failed | unreachable | unavailable` (from real calls only).

**Auth** `POST /auth/register {phone(10-15 digits), pin(6 digits, not trivial), business_name, language}` -> 201 `{token, expiresIn, business}`; the first account adopts pre-existing business 1, later ones create a new business; 409 duplicate phone; 429 too many sign-ups. `POST /auth/login {phone, pin}` -> same shape; 401 generic message; 429 after 5 wrong PINs/10 min. `GET|PATCH /business/profile {name?, preferred_language?}`.

**Dashboard/reports** `GET /dashboard` (today's sales/received/expenses/`recordedCashSurplus`/outstanding, `returningCustomers` this week, recent `transactions`, `customers`, 7-day `weekly`, `lowStock[]`) · `GET /reports/summary?kind=day|week|month` (Asia/Kolkata).

**Transactions** `GET /transactions` · `PATCH /transactions/{type:id} {amount}` (expenses; also syncs a linked stock purchase cost) · `POST /transactions/{type:id}/reverse` (soft reversal + audit; cascades to stock; 404 if missing/other business/already reversed, 409 if blocked, e.g. sale with later payments or stock already used).

**Customers** `GET|POST /customers {name, phone?}` (409 duplicate name) · `GET|PATCH /customers/{id}` (`phone` null/"" clears) · detail includes transactions by customer id.

**Inventory** `GET|POST /products {name, unit, opening_quantity?, low_stock_threshold?, request_id?}` · `GET|PATCH /products/{id}` · `GET /products/{id}/movements` · `POST /inventory/movements {product_id, kind: purchase|adjustment, quantity, unit?, cost?, note?, request_id}` (idempotent on `request_id`; purchase requires `cost` and books one expense; unit must be the same kind as the product's; 409 on mismatch or negative stock) · `GET /inventory/summary` · `GET /inventory/low-stock`.

**Reminders** `GET /reminders[?customer_id]` · `POST /reminders {customer_id, language?}` (text from live balance; 409 if nothing owed) · `POST /reminders/{id}/share-initiated {channel: whatsapp|sms|copy}`. Statuses: `prepared`, `share_initiated` only.

**Voice** `POST /voice/sessions?language=` · `GET /voice/sessions/{id}` (resume: state, question, preview, `expired`) · `POST /voice/sessions/{id}/cancel` · `POST /voice/sessions/{id}/turn` multipart: `request_id` (required; a repeat replays the stored response and never re-executes), `language`, exactly one of `audio`, `text_hint` (dev/test only), `control` (confirm|cancel|correct). Response: `session_id, turn_id, state, transcript, detected_language, intent, assistant_text, requires_confirmation, transaction_preview, committed_transaction_id, audio_url, error, input_source, understanding (groq|rules), understanding_note, speech_source, tts_error, ui_action`. Error codes: `stt_not_configured, stt_bad_audio, stt_auth, stt_rate_limited, stt_timeout, stt_unreachable, stt_empty, stt_failed, session_expired`.
`GET /audio/{id}` (owner-only; onboarding prompts are public, expire in 10 min) · `POST /speech/synthesize {text, language}` · `POST /speech/transcribe`.

**Onboarding (no account yet; 40 calls/10 min/IP)** `POST /onboarding/prompt {step: language|name|name_confirm|welcome, language, name?}` -> `{assistant_text, audio_url, tts_error}` · `POST /onboarding/listen` multipart `{step: language|name, language, audio}` -> `{error, transcript, language | business_name, assistant_text}` (errors: `language_not_understood`, `name_not_understood`, `stt_*`).

## Pricing and billing extension
- `POST /products`: optional `selling_price` (positive decimal rupees per base unit; null means not set).
- `PATCH /products/{pid}`: `selling_price` positive decimal or null to clear. All product views include nullable `sellingPrice` and `purchasePrice` in rupees. Purchase price is derived from the latest non-voided purchase, not a fixed markup.
- `GET /transactions`: sale items include `name`, `quantity`, `unit`, nullable `lineTotal` in rupees. Lines are aggregated by product; historical rows without recorded amounts remain null.
- `POST /voice/sessions/{sid}/turn`: existing form `text_hint` can be used as an explicit typed command, never a fallback after audio fails. Supports `GET_PRICE`, `SET_PRICE`, `STOCK_BATCH`, `BUSINESS_QUERY` (internal intent names). Batch stock purchase uses one atomic commit; price/bill questions are read-only. Named sales fail when product missing or insufficient; normal complete sales assume paid in full unless payment/credit is explicitly unclear. All mutations still require confirmation.
- `understanding_note` is surfaced in the frontend only when a real fallback reason exists. Intentional rule handling is not labelled AI failure.
