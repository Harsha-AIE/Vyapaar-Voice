# VyaparVoice: Your Voice. Your Business.
Voice-first bookkeeping for Indian small businesses: speak a sale, expense or customer payment; the app transcribes (Sarvam), understands (Groq), asks for confirmation, saves to SQLite with deterministic paise arithmetic, and answers in your language (en, hi, te, ta, kn). See `IMPLEMENTATION_STATUS.md` for what is and is not verified.

## Latest update — pricing, bills, stock batches and Docker

### Apply only the changed files (Windows PowerShell)
Stop both development servers first. Back up your existing SQLite database (adjust its path if `DATABASE_URL` differs). Extract the changed-files ZIP to a temporary directory. Copy the contents, including hidden dotfiles, into the existing project root; **do not replace the entire project folder**. Keep your `.env`, `backend/.venv`, `node_modules`, database and existing account. No dependencies were added. The startup upgrade adds nullable selling prices and historical line totals; existing records are preserved and unknown prices remain unset.

```powershell
Copy-Item .\backend\vyaparvoice.db .\backend\vyaparvoice.backup.db
# Adjust archive path to your download location.
$patch = Join-Path $env:TEMP ('vv-update-' + [guid]::NewGuid())
Expand-Archive "$env:USERPROFILE\Downloads\VyaparVoice_Changed_Files.zip" $patch
Get-ChildItem -LiteralPath $patch -Force | Copy-Item -Destination (Get-Location).Path -Recurse -Force
```

Backend (from root, in its existing environment):
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m pytest -q
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Frontend (separate terminal at root):
```powershell
npm run typecheck
npm run lint
npm run test
npm run build
npm run dev
```
Open http://localhost:5173. No database reset or re-seeding is required. If the database was not named `vyaparvoice.db`, back up the configured database instead. Keep existing Groq/Sarvam keys in `backend/.env`. For live use, the documented Qwen default is `GROQ_MODEL=qwen/qwen3.8-27b` (check your account's access). `python scripts/test_groq.py "I spent 500 rupees buying vegetables"` verifies extraction; provider model-list success alone is not inference verification.

### Docker / hackathon submission (no secrets required)
Install Docker with Compose v2. From the project root:
```powershell
docker compose config
docker compose up --build
```
Open http://localhost:3000. This serves the actual React app, not a default server page. Complete the welcome screen by tapping a language, typing a shop name and creating a phone/PIN account. The dashboard starts empty. Use Inventory and **Type command** to operate without provider keys. No `.env` file is needed. Speech features explicitly report missing keys; no fake audio, transcript, or financial data is generated. The Docker database is separate from your local SQLite file and is stored in the `business_data` named volume, together with its generated signing key. `docker compose down` preserves that volume; do not use `down -v` unless you intend to erase its data.

For optional live providers in Docker, set `$env:SARVAM_API_KEY`, `$env:GROQ_API_KEY`, and `$env:GROQ_MODEL` in your local terminal or use an ignored root `.env`. `backend/.env` is deliberately not copied into the container. Do not commit credentials. The root `.env.example` documents Compose placeholders. On a public deployment use HTTPS, an explicitly configured strong secret and production authentication hardening; this Compose setup is for the hackathon demo.

### Pricing and bills
- Add or open a product in Inventory and enter its **selling price per base unit**. The latest purchase cost is calculated separately from actual purchases; never inferred as the selling price. `kg`/`l` items and fixed-price `piece`/`packet` items are grouped separately. Fixed-price stock still counts whole pieces/packets.
- Example: create Rice (kg, selling price ₹10) and Toothpaste (piece, selling price ₹30), with genuine available stock. Ask `How much is 3 kg of rice cost?` or `Bill: 2 kg rice, 1 piece toothpaste`. The bill is a read-only quote. `Sell: 2 kg rice, 1 piece toothpaste` creates a pending cash sale; confirm to commit it. Prices are calculated in integer paise; rounded half-up per line when needed.
- `Customer bought 2kg rice for 20rs` defaults to fully paid when payment/credit is not mentioned. Confirm once to save. `Ramesh bought 2kg rice, total is 200, paid 20` records ₹180 due on confirmation. A credit sale needs a customer name. Explicitly unpaid/unclear payment is never defaulted to paid in full. If an initial sale is missing its total and has no catalogue lines, the existing clarification flow remains.
- `I bought to fill stock with 1kg tomato-20rs/kg, 3kg rice - 9rs/kg` creates a single pending batch, ₹47 total; each stock line books one expense, all in one atomic commit. A failed line rolls back the entire batch. Existing stock quantities and sale prices are not silently overwritten.
- Insufficient or untracked named stock blocks a sale before confirmation and again during saving. Restock or add the item, then retry. Anonymous/general sales without item details remain supported.
- Database questions: price quotes, sales and expenses summaries, customer history, top customers, product quantities sold, debtors, estimated retail stock value, and recent transactions. The model chooses allowlisted operations scoped to the logged-in business; it cannot query arbitrary SQL or access other businesses, credentials or PIN hashes. Broad unsupported questions may need clarification. Some new report headings remain English.
- Transactions shows itemized lines where available, paid amount, outstanding amount, and CSV export of the visible filtered list (latest 200 records from the existing API). Historical sale prices do not change when current catalogue prices change. Older records without line details remain unknown rather than invented.

## Try it
(Sign in first.) "Ramesh bought groceries worth 800 and paid 500" -> hear the confirmation -> "yes". Then "I spent 400 rupees on vegetables", "Ramesh paid 300 rupees", "How much business did I do today?", "How many customers came back this week?". Say "no, change it to 400" before confirming to correct a pending entry. Stock: "I bought 20 kilos of rice for 800 rupees", "How much rice do I have?", "What is running low?", "Ramesh bought 2 kilos of rice for 100 and paid 40". Reminders: "Remind Ramesh about his balance" (prepares text; you review and share it from the customer page; nothing is sent automatically).

## Troubleshooting
`stt_not_configured` / `not_configured` in Settings: key or `GROQ_MODEL` missing in the env actually loaded. `auth_failed`: key rejected. Uses rules mode: Groq unavailable (see `understanding_note`). No spoken reply: TTS failed; text still shown and the browser voice is labelled as fallback. Microphone needs `localhost` or HTTPS.
## Privacy / limits
Audio and transcripts are sent to Sarvam; transcripts to Groq. Recordings are not stored; generated speech is held in memory for 10 minutes. Accounts use phone + 6-digit PIN (prototype; add OTP for production). Requests made offline are kept on the phone and shown as NOT saved until the server answers. See `IMPLEMENTATION_STATUS.md`.
