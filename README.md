# VyaparVoice — Your Voice. Your Business.

**A multilingual, voice-first business management assistant for Indian small businesses.**

VyaparVoice simplifies everyday business operations by allowing merchants to manage sales, expenses, inventory, customer credit and financial reports through natural voice commands.

Built for local shopkeepers, kirana stores, street vendors and small retailers, VyaparVoice bridges the gap between traditional bookkeeping and digital business management through conversational AI and regional language support.

---

## Overview

Small business owners often rely on handwritten notebooks, manual calculations and memory to manage their daily operations. Conventional accounting applications can introduce additional complexity through extensive data entry, unfamiliar interfaces and language barriers.

VyaparVoice provides a conversational alternative that enables merchants to record transactions, manage inventory, calculate bills and retrieve business insights simply by speaking.

The application combines multilingual speech recognition, AI-powered intent extraction and deterministic backend calculations to deliver an accessible and reliable business management experience.

## Key Features

### Voice-First Business Management

- Natural language interaction through voice and text.
- Support for English, Hindi, Telugu, Tamil and Kannada.
- Understanding of mixed-language and romanized commands.
- Voice-assisted business onboarding.
- Spoken confirmations and responses.
- Transaction correction and cancellation before saving.

### Sales and Billing

- Voice-based sales recording.
- Automatic itemized bill calculation using stored selling prices.
- Support for weight-based, volume-based and fixed-price products.
- Full-payment assumption for ordinary sales without stated credit.
- Partial payments and outstanding balance calculation.
- Read-only bill quotations.
- Historical transaction and itemized sales records.
- CSV export of filtered transaction records.

### Inventory Management

- Product creation and stock tracking.
- Selling price configuration per kilogram, litre, piece or packet.
- Separate purchase costs and selling prices.
- Multiple stock purchases through a single command.
- Automatic inventory updates following confirmed transactions.
- Low-stock alerts.
- Insufficient stock validation.
- Atomic batch purchases to prevent partial updates.
- Historical pricing preservation.

### Customer and Credit Management

- Customer-specific transaction history.
- Outstanding credit tracking.
- Partial and complete repayment recording.
- Automatic customer balance updates.
- Repeat-customer insights.
- Payment reminder generation.
- WhatsApp and SMS sharing options.

Payment reminders are prepared for merchant review and sharing. Messages are not sent automatically.

### Financial Reports and Business Insights

- Daily, weekly and monthly sales summaries.
- Expense tracking.
- Cash inflow and outflow monitoring.
- Outstanding customer balances.
- Product-wise sales quantities.
- Top-customer insights.
- Estimated retail inventory valuation.
- Database-backed conversational queries.

### Reliability and Security

- Phone number and PIN-based authentication.
- Business-level data isolation.
- Deterministic financial calculations using integer paise.
- Confirmation-based transaction processing.
- Offline request queueing.
- Duplicate transaction prevention.
- Rule-based fallback when the AI provider is unavailable.
- Text-based operation without external AI credentials.
- Persistent SQLite storage.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| UI | Tailwind CSS, shadcn/ui |
| Backend | Python, FastAPI, Uvicorn |
| Database | SQLite |
| Speech-to-Text | Sarvam AI — Saaras |
| Text-to-Speech | Sarvam AI — Bulbul |
| Language Understanding | Groq API, Qwen |
| Data Validation | Pydantic |
| Offline Storage | IndexedDB |
| Backend Testing | Pytest |
| Frontend Testing | Vitest |
| Deployment | Docker, Docker Compose, Nginx |

---

## System Architecture

```mermaid
flowchart TD
    A[User Voice or Text Input] --> B{Input Type}
    B -->|Voice| C[Sarvam Speech-to-Text]
    B -->|Text| D[Intent Processing]
    C --> D
    D --> E[Groq LLM]
    E --> F[Structured Intent Validation]
    E -->|Provider Failure| G[Rule-Based Parser]
    G --> F
    F --> H[FastAPI Business Logic]
    H --> I{Operation Type}
    I -->|Read Operation| J[Database Query]
    I -->|Write Operation| K[Transaction Confirmation]
    K -->|Confirmed| L[Deterministic Financial Processing]
    L --> M[(SQLite Database)]
    M --> J
    J --> N[Response Generation]
    L --> N
    N --> O[Sarvam Text-to-Speech]
    N --> P[Frontend Response]
    O --> P
```

VyaparVoice separates language understanding from financial execution. The AI model identifies the user's intent and extracts relevant information, while the backend validates transactions, performs calculations and manages persistent data.

The language model does not have unrestricted database access. Business queries are executed through predefined, authenticated operations scoped to the active business.

---

## Getting Started

### Prerequisites

For Docker-based deployment:

- Docker
- Docker Compose v2

For local development:

- Python 3.11 or compatible version
- Node.js and npm
- Git

Sarvam AI and Groq API credentials are optional for basic text-based operation and required for the corresponding cloud AI features.

## Quick Start — Docker

Docker is the recommended way to launch the prototype.

From the project root:

```bash
docker compose up --build
```

Open the application at:

**http://localhost:3000**

The Docker configuration includes the React frontend, FastAPI backend, Nginx reverse proxy and persistent SQLite storage.

### Running Without API Keys

VyaparVoice supports startup without an `.env` file or external AI credentials.

Users can:

- Create a business account.
- Select their preferred language.
- Access the dashboard.
- Manage inventory and product prices.
- Record supported transactions using typed commands.
- View customer balances and financial reports.

Cloud speech and AI features display an appropriate unavailable or configuration-required message when credentials are missing.

No simulated AI responses or fabricated financial records are generated.

### Stopping the Application

```bash
docker compose down
```

Application data is preserved in the `business_data` Docker volume.

To delete the containers and persistent application data:

```bash
docker compose down -v
```

**Warning:** Removing the volume permanently deletes the associated Docker database.

---

## Local Development

### Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate the environment on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the backend server:

```bash
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend is available at:

```text
http://localhost:8000
```

### Frontend Setup

From the project root:

```bash
npm ci
npm run dev
```

The frontend is available at:

```text
http://localhost:5173
```

---

## Environment Configuration

The repository includes `.env.example` files documenting supported environment variables.

### Backend Environment

Create `backend/.env` for optional cloud AI functionality.

```env
APP_ENV=development

# Sarvam AI
SARVAM_API_KEY=
SARVAM_STT_MODEL=saaras:v4
SARVAM_STT_MODE=transcribe
SARVAM_TTS_MODEL=bulbul:v4-flash
SARVAM_TTS_SPEAKER=simran_en_customer
SARVAM_TTS_CODEC=mp3

# Groq
GROQ_API_KEY=
GROQ_MODEL=qwen/qwen3.8-27b

# Database
DATABASE_URL=sqlite:///./vyaparvoice.db

# Application Configuration
CORS_ORIGINS=http://localhost:5173
REQUEST_TIMEOUT_SECONDS=60
MAX_AUDIO_BYTES=5242880
```

The Groq model is configurable and must be accessible through the configured API account.

### Frontend Environment

Create a `.env` file in the project root when custom frontend configuration is required.

```env
VITE_API_BASE_URL=/api/v1
```

### Docker Environment

For optional AI functionality within Docker, configure the following variables in the root `.env` file or export them through the local shell:

```env
SARVAM_API_KEY=
GROQ_API_KEY=
GROQ_MODEL=qwen/qwen3.8-27b
```

The backend's local `.env` file is not copied into the Docker container.

Actual credentials must never be committed to version control.

---

## Application Usage

### Business Onboarding

1. Select a preferred language.
2. Enter or speak the business name.
3. Create an account using a phone number and PIN.
4. Configure products and selling prices in Inventory.
5. Begin recording transactions through voice or text.

### Example Commands

| Operation | Example Command |
|---|---|
| Record a sale | Ramesh bought groceries worth 800 and paid 500. |
| Record an expense | I spent 400 rupees on vegetables. |
| Record a payment | Ramesh paid 300 rupees towards his balance. |
| Record a stock purchase | I bought 20 kg of rice for 800 rupees. |
| Record multiple stock purchases | I bought to fill stock with 1kg tomato-20rs/kg, 3kg rice-9rs/kg. |
| Check inventory | What stock do I have? |
| Check product availability | How much rice do I have? |
| Check selling price | How much does 3 kg of rice cost? |
| Generate a bill quotation | Bill: 2 kg rice, 1 piece toothpaste. |
| Record an itemized sale | Sell: 2 kg rice, 1 piece toothpaste. |
| Check low stock | What products are running low? |
| Check outstanding credit | Who owes me money? |
| View customer history | Show Ramesh's purchase history. |
| View sales summary | How much business did I do today? |
| View repeat customers | How many customers came back this week? |
| Prepare a reminder | Remind Ramesh about his balance. |
| Correct a pending transaction | No, change the amount to 400 rupees. |
| Cancel a transaction | Cancel this transaction. |

Product-based operations require corresponding inventory records and selling prices.

### Multilingual Interaction

| Language | Example |
|---|---|
| English | What stock do I have? |
| Telugu | నా దగ్గర ఏ స్టాక్ ఉంది? |
| Hindi | मेरे पास कितना स्टॉक है? |
| Tamil | என்னிடம் என்ன ஸ்டாக் உள்ளது? |
| Kannada | ನನ್ನ ಬಳಿ ಯಾವ ಸ್ಟಾಕ್ ಇದೆ? |
| Mixed language | రమేష్ 4 kg rice తీసుకున్నాడు, total 200 rupees, paid 20 rupees. |

Regional-language commands are processed through the multilingual speech and language-understanding pipeline. Coverage and recognition quality depend on provider availability, pronunciation and audio conditions.

---

## Business Logic

### Automatic Billing

Product prices are retrieved from the inventory database rather than generated by the language model.

For example:

| Product | Quantity | Selling Price | Amount |
|---|---:|---:|---:|
| Rice | 2 kg | ₹50/kg | ₹100 |
| Toothpaste | 1 piece | ₹30/piece | ₹30 |
| **Total** | | | **₹130** |

An ordinary sale without an explicit credit or partial-payment statement is treated as fully paid.

### Partial Payments

For the command:

> Ramesh bought groceries worth 800 rupees and paid 500 rupees.

The system calculates:

| Field | Amount |
|---|---:|
| Total sale | ₹800 |
| Amount received | ₹500 |
| Outstanding balance | ₹300 |

The customer balance is updated after confirmation.

### Inventory Validation

Named product sales are validated against available stock before confirmation and again before committing the transaction.

If the available stock is insufficient, the transaction is rejected without modifying inventory or financial records.

### Batch Stock Purchases

Multiple products can be included in a single stock purchase.

Each item retains its own quantity, unit and purchase cost. All entries are processed within an atomic database transaction.

If any item fails validation, the entire batch is rejected.

### Financial Accuracy

All authoritative monetary calculations are performed by the backend using integer paise.

This prevents floating-point inconsistencies and separates AI interpretation from financial execution.

Historical sale prices remain unchanged when current product prices are updated. Cash flow is reported separately from accounting profit.

---

## AI Integration and Fallback Strategy

| Component | Responsibility | Fallback |
|---|---|---|
| Sarvam STT | Multilingual speech transcription | Typed commands |
| Groq LLM | Intent extraction and entity recognition | Deterministic rule-based parser |
| Pydantic | Structured output validation | Reject invalid output or request clarification |
| Sarvam TTS | Spoken responses | Text responses and labelled browser speech fallback |
| Network connectivity | Cloud provider communication | Offline request queue |
| SQLite | Persistent business records | Database transaction rollback on failure |

Provider configuration is separated from business logic, allowing supported AI models and services to be changed without redesigning the financial processing engine.

Offline requests remain marked as unsaved until acknowledged by the backend.

---

## Testing and Quality Assurance

### Backend Tests

```bash
cd backend
python -m pytest -q
```

### Frontend Tests

```bash
npm run test
```

### Type Checking and Linting

```bash
npm run typecheck
npm run lint
```

### Production Build

```bash
npm run build
```

### AI Provider Verification

From the backend directory:

```bash
python scripts/check_providers.py
```

Verify live intent extraction:

```bash
python scripts/test_groq.py "I spent 500 rupees buying vegetables"
```

Verify multilingual intent extraction:

```bash
python scripts/test_groq.py "నా దగ్గర ఏ స్టాక్ ఉంది?" --language te
```

A successful provider configuration check confirms credentials and model availability but does not independently establish successful inference.

### Representative Test Scenarios

| Test Scenario | Expected Behaviour |
|---|---|
| Fully paid sale | Outstanding balance remains zero. |
| Partial payment | Correct customer credit is recorded. |
| Customer repayment | Outstanding balance decreases appropriately. |
| Multi-item billing | Total is calculated from stored product prices. |
| Multi-item stock purchase | All valid items are committed atomically. |
| Insufficient stock | Sale is rejected without modifying records. |
| Transaction correction | Corrected values replace pending values before confirmation. |
| Transaction cancellation | No financial record is created. |
| Duplicate request | Transaction is not recorded twice. |
| Invalid AI response | Output is rejected or processed through the fallback parser. |
| Business isolation | Users cannot access another business's records. |
| Missing API credentials | Application starts with supported text-based functionality. |

Detailed verification status and remaining test requirements are documented in `IMPLEMENTATION_STATUS.md`.

---

## Project Structure

```text
VyaparVoice/
├── backend/
│   ├── app/
│   │   ├── prompts/
│   │   ├── routers/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── config.py
│   │   ├── conversation.py
│   │   ├── db.py
│   │   ├── finance.py
│   │   ├── parser.py
│   │   └── main.py
│   ├── scripts/
│   ├── tests/
│   ├── .env.example
│   ├── Dockerfile
│   └── requirements.txt
├── src/
│   ├── components/
│   ├── hooks/
│   ├── pages/
│   ├── providers/
│   ├── services/
│   └── utils/
├── .env.example
├── .dockerignore
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── nginx.conf
├── package.json
├── README.md
└── IMPLEMENTATION_STATUS.md
```

---

## Privacy and Data Protection

- Business records are persisted in SQLite.
- Authenticated operations are scoped to the active business.
- PINs are stored in hashed form.
- API credentials remain server-side.
- Audio and transcripts are processed by Sarvam AI.
- Transcripts are processed by Groq for intent extraction.
- Original recordings are not retained by the backend.
- Generated speech is temporarily retained in memory.
- Offline requests are stored locally until synchronization.
- Financial transactions require validation and confirmation.

VyaparVoice is a hackathon prototype. Production deployment requires additional authentication hardening, HTTPS, privacy controls and operational security measures.

---

## Troubleshooting

| Issue | Resolution |
|---|---|
| AI provider not configured | Verify the applicable environment variables. |
| Authentication failure | Verify provider credentials and model access. |
| Rule-based mode displayed | Inspect the understanding note for the provider failure reason. |
| Invalid model output | Review backend intent extraction and validation logs. |
| Microphone unavailable | Enable browser microphone permissions and use localhost or HTTPS. |
| Spoken response unavailable | Review TTS configuration; text responses remain available. |
| Insufficient stock | Restock or configure the required product. |
| Missing product price | Configure the product's selling price in Inventory. |
| Offline request pending | Restore connectivity and allow synchronization. |

---

## Current Scope and Limitations

VyaparVoice is a functional proof of concept designed to demonstrate voice-first business management.

Current limitations include:

- Cloud-based speech recognition and synthesis require network access and provider credentials.
- Rule-based processing supports a limited set of natural language commands.
- Conversational database queries are restricted to supported business operations.
- Some newer interface labels remain in English.
- Authentication uses a prototype phone number and PIN mechanism.
- CSV export is limited to the currently retrieved transaction records.
- Complete production accounting, tax compliance and regulatory reporting are outside the current scope.

## Future Roadmap

- Enhanced regional language and accent recognition.
- Improved offline speech-processing capabilities.
- Expanded conversational business analytics.
- Supplier and purchase-order management.
- Barcode-based inventory operations.
- GST-compliant invoice generation.
- Multi-device synchronization.
- OTP authentication and account recovery.
- Advanced demand forecasting and stock recommendations.
- Production-grade deployment and monitoring.

---

## Vision

VyaparVoice aims to make digital business management accessible to small merchants regardless of their language, technical experience or familiarity with accounting software.

By replacing complicated data entry with natural conversations, VyaparVoice enables business owners to spend less time managing records and more time serving their customers.

**VyaparVoice — Your Voice. Your Business.**
