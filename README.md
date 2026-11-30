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
8. The