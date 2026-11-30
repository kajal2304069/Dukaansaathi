# 🛍️ DukaanSaathi — Voice-First AI Assistant for Kirana Shopkeepers

**DukaanSaathi** is a voice-first digital assistant designed to help local kirana shopkeepers manage their daily shop operations through natural conversations in Hindi, Hinglish, or English.

Instead of typing complicated forms, shopkeepers can simply speak commands like:

> 🗣️ *"Ramesh ne 500 rupaye udhaar liye."*

DukaanSaathi understands the command, extracts the customer name and amount, displays a confirmation card, and updates the ledger only after the shopkeeper confirms.

> **"Done! Ramesh ka total udhaar ab ₹1,200 hai."**

The application simplifies bookkeeping, customer credit tracking, inventory management, and reminders while keeping the interface accessible for users who may not be comfortable with traditional digital applications.

**DukaanSaathi records transactions — it never moves money.**

---

## ✨ Key Features

### 🎙️ Voice-First Interaction
- Speak naturally instead of navigating complex forms.
- Supports Hindi (देवनागरी), Hinglish, and English.
- Automatic speech recognition using Faster-Whisper.
- Browser speech recognition fallback.
- Text input fallback when voice recognition is unavailable.
- Voice responses using browser Speech Synthesis.
- Automatically stops recording when speech ends.

### 🧠 Intelligent Command Understanding
- Rule-based intent extraction for common shop operations.
- Hindi, Hinglish, and English number parsing.
- Customer name and product recognition.
- Fuzzy matching for similar customer names.
- Handles common speech recognition errors and variations.
- Optional Gemini AI fallback for commands the rule-based parser cannot confidently understand.
- Clarification prompts when information is missing or ambiguous.

### 💰 Digital Udhaar Ledger
Manage customer credit through natural voice commands.

Example:

```text
"Ramesh ne 500 rupaye udhaar liye"
```

The assistant identifies:
- Customer: Ramesh
- Transaction: Credit
- Amount: ₹500

After confirmation, the transaction is recorded and the customer's outstanding balance is recalculated.

### 📦 Inventory Management
- Track products and stock quantities.
- Record stock additions and reductions.
- Update inventory using voice commands.
- Maintain transaction-based stock records.

### 👥 Customer Management
- Maintain customer records for each shop.
- Track individual customer credit balances.
- Search customers using names.
- Detect similar names and request clarification.
- View customer transaction history.

### 🔔 Reminders
- Create and manage reminders for shop-related activities.
- Keep important follow-ups organized.

### 🔐 Multi-Shop Authentication
- Every kirana store has an independent account.
- Shop data is isolated between users.
- Passwords are hashed using PBKDF2.
- Sessions use signed authentication tokens.
- A demo account is available for testing.

### 📱 Responsive Interface
- Mobile and tablet: bottom navigation with a large microphone button.
- Desktop: sidebar navigation.
- Responsive layouts for different screen sizes.
- Designed to make voice interaction the primary workflow.

---

## 🗣️ Example Voice Commands

| Voice Command | Action |
|---|---|
| "Ramesh ne 500 rupaye udhaar liye" | Record ₹500 credit |
| "Ramesh ne 200 rupaye wapas kiye" | Record ₹200 repayment |
| "Ramesh ka udhaar kitna hai?" | Check customer balance |
| "10 kilo chawal stock mein add karo" | Add inventory |
| "5 biscuit packet bech diye" | Reduce stock |
| "Aaj ka hisaab batao" | View daily summary |
| "Ramesh ko payment reminder dena" | Create reminder |

*Commands depend on the supported intents and parser implementation.*

---

## 🔄 How It Works

```mermaid
flowchart TD
    A[Shopkeeper speaks or types] --> B[Speech Recognition]
    B --> C[Whisper / Browser Speech Recognition]
    C --> D[Intent Extraction]
    D --> E{Command understood?}
    E -->|Yes| F[Extract name, amount, quantity]
    E -->|Uncertain| G[Gemini fallback / clarification]
    G --> F
    F --> H[Confirmation Card]
    H --> I{Shopkeeper confirms?}
    I -->|Yes| J[Save Transaction]
    I -->|No| K[Cancel Transaction]
    J --> L[Update Ledger / Inventory]
    L --> M[Generate Voice Response]
```

### Workflow

1. The shopkeeper speaks or types a command.
2. The speech recognition engine converts speech into text.
3. The intent parser identifies the requested operation.
4. Customer names, amounts, quantities, and products are extracted.
5. Missing or ambiguous information triggers a clarification.
6. A confirmation card displays the extracted information.
7. The shopkeeper confirms or cancels the action.
8. The backend saves the transaction.
9. Balances and inventory are recalculated from transaction records.
10. The assistant provides a voice response.

---

## 🛡️ Safety & Data Integrity

DukaanSaathi is designed to prevent accidental or incorrect record updates.

- **Confirmation required:** Nothing is saved without explicit confirmation.
- **Editable confirmation cards:** Names, amounts, and quantities can be corrected before saving.
- **Ambiguity detection:** Similar customer names are flagged instead of silently selecting one.
- **Missing information handling:** The assistant asks follow-up questions when required fields are missing.
- **Transaction-based balances:** Customer balances are derived from transaction history.
- **Transaction-based inventory:** Stock changes are calculated from inventory records.
- **Duplicate protection:** Double-taps and repeated confirmations are protected against duplicate saves.
- **Shop isolation:** Every authenticated shop can access only its own data.
- **No financial execution:** The system only records transactions; it does not transfer money, initiate payments, or connect to payment gateways.

---

## 🏗️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React.js, Vite |
| Styling | Tailwind CSS |
| Backend | FastAPI |
| Database ORM | SQLAlchemy |
| Database | Supabase PostgreSQL |
| Local Development Database | SQLite |
| Speech-to-Text | Faster-Whisper |
| Speech Recognition Fallback | Web Speech API |
| Intent Extraction | Rule-Based NLP |
| AI Fallback | Gemini API |
| Voice Output | Browser Speech Synthesis |
| Authentication | Signed Tokens |
| Password Security | PBKDF2 |
| API Communication | REST |
| Testing | Pytest |

---

## 🧩 System Architecture

```text
┌─────────────────────────────────────────────┐
│               Frontend                     │
│                                             │
│   React + Vite + Tailwind CSS              │
│                                             │
│   🎙️ Voice Interface                       │
│   📝 Text Input                            │
│   📊 Dashboard                             │
│   👥 Customers                             │
│   💰 Hisaab / Ledger                       │
│   📦 Inventory                             │
│   🔔 Reminders                             │
└──────────────────────┬──────────────────────┘
                       │ REST API
                       ▼
┌─────────────────────────────────────────────┐
│               FastAPI Backend              │
│                                             │
│   Authentication                           │
│   Speech Processing                        │
│   Intent Parsing                           │
│   Transaction Management                    │
│   Customer Management                       │
│   Inventory Management                      │
│   Reminder Management                       │
│   Confirmation & Validation                │
└──────────────────────┬──────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────┐
│           SQLAlchemy ORM                   │
└──────────────────────┬──────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────┐
│        PostgreSQL / SQLite                 │
│                                             │
│   Shops                                    │
│   Customers                                │
│   Transactions                             │
│   Inventory                                │
│   Reminders                                │
└─────────────────────────────────────────────┘
```

---

## 🎤 Speech Recognition Pipeline

DukaanSaathi uses a fallback-based speech recognition pipeline to support different environments.

### Primary: Faster-Whisper

Speech is processed on the server using Faster-Whisper.

- Supports Hindi and multilingual speech.
- Automatically detects language.
- Uses shop-related vocabulary and customer names as recognition hints.
- Converts recorded audio into text.
- The model is downloaded on first use.

### Fallback: Browser Speech Recognition

If server-side Whisper is unavailable, the application can use browser speech recognition.

### Final Fallback: Text Input

If microphone permissions or speech recognition are unavailable, the shopkeeper can type the command manually.

```text
Faster-Whisper
      ↓
Browser Speech Recognition
      ↓
Manual Text Input
```

---

## 🧠 Intent Extraction

The system primarily uses a lightweight rule-based parser to understand shopkeeper commands.

It extracts structured information such as:

```json
{
  "intent": "credit_transaction",
  "customer_name": "Ramesh",
  "amount": 500,
  "currency": "INR"
}
```

The parser supports:

- Hindi number expressions
- Hinglish number expressions
- English numbers
- Customer name matching
- Product name matching
- Common variations in spoken commands
- Fuzzy matching
- Missing-field detection

For commands that cannot be confidently understood, an optional Gemini integration can help interpret the sentence.

AI interpretation does not directly save transactions. The confirmation workflow remains mandatory.

---

## 🔐 Authentication & Multi-Tenant Data Isolation

Each kirana shop creates its own account.

### Registration

A new shop registers with:

- Shop name
- Mobile number or username
- Password

### Authentication

- Passwords are stored as PBKDF2 hashes.
- Authentication sessions use signed tokens.
- API requests are authenticated.
- Shop ownership is checked when accessing records.

### Data Isolation

Each shop has its own:

- Customers
- Transactions
- Inventory
- Reminders

One shop cannot access another shop's records.

### Demo Account

A demo account is automatically created on first startup when demo seeding is enabled.

| Field | Value |
|---|---|
| Username | `demo` |
| Password | `demo123` |

Demo data includes a customer named Ramesh with an initial credit balance of ₹700.

Therefore:

```text
Initial balance: ₹700
New credit:     ₹500
--------------------
Total balance: ₹1,200
```

For production deployments, disable demo account creation:

```env
SEED_DEMO=false
```

---

## 🚀 Getting Started

### Prerequisites

Install the following:

- Python 3.10+
- Node.js and npm
- Git
- Optional: Supabase account
- Optional: Gemini API key

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/DukaanSaathi.git

cd DukaanSaathi
```

### 2. Set Up the Backend

```bash
cd backend

python -m venv venv
```

Activate the environment.

**Windows:**

```bash
venv\Scripts\activate
```

**Linux/macOS:**

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create your `.env` file:

```bash
cp .env.example .env
```

Configure the environment variables as required:

```env
DATABASE_URL=
GEMINI_API_KEY=

WHISPER_MODEL=small

SEED_DEMO=true
```

If `DATABASE_URL` is empty, the application automatically uses SQLite.

### 4. Start the Backend

```bash
uvicorn app.main:app --reload --port 8000
```

Backend:

```text
http://localhost:8000
```

API documentation:

```text
http://localhost:8000/docs
```

### 5. Set Up the Frontend

Open a new terminal:

```bash
cd frontend

npm install

npm run dev
```

Frontend:

```text
http://localhost:5173
```

During development, Vite proxies API requests to the FastAPI backend.

---

## 🏗️ Production Build

To build the frontend:

```bash
cd frontend

npm install

npm run build
```

The generated frontend build can be served by FastAPI, allowing the application to run from a single backend server.

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open:

```text
http://localhost:8000
```

---

## 🗄️ Database Setup

### SQLite

SQLite is used automatically when no database URL is configured.

It is useful for:

- Local development
- Testing
- Quick demos
- Offline experimentation

### Supabase PostgreSQL

To use Supabase:

1. Create a Supabase project.
2. Open **Project Settings → Database**.
3. Copy the PostgreSQL connection URI.
4. Add it to `backend/.env`.

```env
DATABASE_URL=your_supabase_postgresql_connection_string
```

Tables are created automatically during application startup.

Alternatively, use the provided schema:

```text
supabase/schema.sql
```

and execute it in the Supabase SQL Editor.

---

## 🎙️ Configure Whisper

Faster-Whisper is included in the backend requirements.

```bash
pip install faster-whisper
```

Configure the model:

```env
WHISPER_MODEL=small
```

| Model | Recommendation |
|---|---|
| `base` | Faster inference, suitable for quick testing |
| `small` | Recommended balance for Hindi/Hinglish |
| `medium` | Better accuracy, requires more computational resources |

The model is downloaded when speech recognition is used for the first time.

The speech recognition pipeline is optimized using shop-related vocabulary and customer names to improve recognition accuracy.

---

## 📱 Using DukaanSaathi on a Phone

Mobile browsers require microphone access through a secure context.

Microphone access is generally available on:

- HTTPS websites
- `localhost`

To access the application from another device on your Wi-Fi, use an HTTPS tunnel such as ngrok:

```bash
ngrok http 8000
```

Alternatively, configure HTTPS for your development server.

If microphone access is unavailable, the text input remains usable.

---

## 🧪 Testing

Backend tests are written using Pytest.

Run the tests:

```bash
cd backend

python -m pytest
```

Tests cover backend workflows and transaction processing using SQLite, including voice-command processing flows.

---

## 📂 Project Structure

```text
DukaanSaathi/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── models/
│   │   ├── routes/
│   │   ├── services/
│   │   ├── auth/
│   │   ├── speech/
│   │   └── ...
│   │
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── vite.config.js
│
├── supabase/
│   └── schema.sql
│
└── README.md
```

*The exact internal folder structure may vary based on the implementation.*

---

## 🌍 Vision

Millions of small shopkeepers manage daily transactions using notebooks, memory, and manual calculations.

DukaanSaathi aims to make digital bookkeeping accessible by removing the need for:

- Complicated forms
- Typing-intensive workflows
- Technical knowledge
- English-only interfaces

By making technology conversational, the goal is to help local businesses adopt digital record-keeping in a way that feels familiar, simple, and trustworthy.

---

## 🔮 Future Enhancements

- WhatsApp reminders for customers
- Daily and monthly business summaries
- Low-stock alerts
- Voice-based analytics
- Offline-first transaction support
- More regional Indian languages
- Improved multilingual speech recognition
- Customer payment history visualization
- AI-powered business insights
- Exportable reports
- PWA installation
- Better noise-resistant voice processing

---

## 🤝 Contributing

Contributions, feature suggestions, bug reports, and feedback are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Commit your changes.
4. Submit a pull request.

---

## 👩‍💻 Built With

Designed and developed to make everyday bookkeeping easier for India's local kirana businesses through voice-first technology, multilingual interaction, and safe digital record-keeping.

**DukaanSaathi — Your shop's everyday digital companion.** 🛍️🎙️

