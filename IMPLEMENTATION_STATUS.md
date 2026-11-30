# Latest pricing and hackathon update

- **Backend verified:** 144 tests passed in this environment, including 9 new tests and one intentionally revised unknown-stock assertion. Includes keyless authenticated HTTP tests through FastAPI TestClient, atomic stock purchases, cash-sale default, explicit partial payment, price quoting, historical item totals and tenant isolation. No real provider credentials were used.
- **Implemented, not independently verified in browser:** pricing controls and separate fixed-price inventory group, typed commands, CSV export, itemized transaction display, truthful Groq fallback messages.
- **Docker setup implemented, not built here:** Compose exposes port 3000, Nginx serves React and proxies `/api`, keyless onboarding and SQLite persistence. Docker executable unavailable in this environment. `npm ci` could not download packages (DNS EAI_AGAIN), so updated frontend typecheck/lint/test/build are pending local execution. Previous frontend checks apply to the input archive only.
- **Live AI unverified for this patch:** Qwen non-reasoning JSON mode, nullable arrays/booleans normalization, validation logging and expanded intent extraction. Sarvam integration retained. Run local provider scripts and microphone tests.
- **Scope:** read-only allowlisted database questions, not arbitrary LLM SQL. Financial confirmation retained. Purchase price is distinct from selling price. Existing database is upgraded additively. New UI labels and some report headings are English; native-language review remains pending. Public production deployment, OTP, revocation, arbitrary queries and the previously identified dependency audit findings are not resolved.

---

## Previous archive's reported status (historical, not verification of this update)


Legend: **VERIFIED** = executed (build sandbox, or reported by you from your own runs). **NOT LOCALLY VERIFIED** = code complete and unit-tested with mocks, never exercised against a live provider/browser/phone. **NOT IMPLEMENTED**.

| Area | Status |
|---|---|
| Backend: 135 pytest tests (isolated DB per test; provider calls mocked only inside tests) | VERIFIED |
| Frontend: `typecheck`, `lint`, `build` clean; 12 Vitest tests (offline queue, share links) | VERIFIED |
| Real-HTTP smoke test on a running uvicorn (register, 2 businesses, stock, purchase, sale with stock deduction, isolation) | VERIFIED |
| Sarvam TTS, Sarvam STT (audio file), Groq extraction, full pipeline via `scripts/*` | VERIFIED by you (your PowerShell runs: all checks passed; audio sale transcribed, confirmed, saved, dashboard updated) |
| Accounts: phone + 6-digit PIN, scrypt hashing, signed 7-day tokens, login lockout (5 wrong PINs / 10 min), register rate limit | VERIFIED (pytest). Not exercised in a browser |
| Business isolation (customers, transactions, products, reminders, voice sessions, generated audio) | VERIFIED (pytest + HTTP smoke): another business gets 404, never someone else's data |
| First account adopts your existing single-business data (legacy business 1) | VERIFIED (pytest) |
| Inventory: products, units (kg/l/piece/packet, g/ml/dozen converted exactly), purchases booking ONE expense, adjustments, low-stock, sale-item deduction, reversal cascades, negative-stock protection | VERIFIED (pytest + HTTP smoke) |
| Voice inventory (buy stock, add product, how much X, low stock) and sale items | VERIFIED with injected intents + mocked Groq; NOT LOCALLY VERIFIED with a live microphone/Groq |
| Payment reminders (prepared text from live balance; "share_initiated" only, never "sent/delivered") | VERIFIED (pytest). WhatsApp/SMS links NOT LOCALLY VERIFIED on a phone |
| Voice onboarding endpoints (spoken language + shop name, TTS prompts, rate limited) | VERIFIED with mocks. NOT LOCALLY VERIFIED with live Sarvam in a browser |
| Offline queue (IndexedDB outbox, same-request-id retries, no commit without server ack, resume interrupted conversation) | Logic VERIFIED (Vitest + pytest replay tests). NOT LOCALLY VERIFIED in a real browser going offline/online |
| Authenticated audio playback via fetched blobs | NOT LOCALLY VERIFIED in a browser |
| Localized responses en/hi/te/ta/kn | IMPLEMENTED; non-English wording needs native-speaker review. UI labels: en/hi/te (Tamil/Kannada UI labels fall back to English) |
| Playwright end-to-end tests | NOT IMPLEMENTED |
| Alembic | NOT ADOPTED (idempotent startup upgrade `db._upgrade`; new tables via `create_all`) |
| OTP / PIN reset, token revocation on logout (tokens are stateless; logout is client-side), shared-store rate limiting | NOT IMPLEMENTED |
| Voice editing of product thresholds, generic `POST /transactions`, `/settings` endpoint | NOT IMPLEMENTED (UI/REST cover product edits; voice + UI cover transactions) |
| HTTPS deployment, Postgres run, Docker | NOT IMPLEMENTED / NOT VERIFIED |

Design rules that hold everywhere: money is integer paise; stock is integer thousandths; the LLM only fills a schema and can never confirm, calculate or reach the database; yes/no is decided by rules; every write needs a confirmation bound to the current pending revision; reversal never deletes (audit kept); inventory purchases are counted once, as an expense.
