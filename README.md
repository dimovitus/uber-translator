# Uber Translator

Monorepo with two apps:

| Component | Description |
|-----------|-------------|
| **[Uber Translator](apps/bot/)** | Telegram vocabulary trainer — SRS, games, AI, gamification, Telegram Stars monetization |
| **Web Translator** | Lightweight React (Vite) translator for quick text translation in the browser |

The main product is **Uber Translator**: users build a personal dictionary, review words on a schedule, complete interactive exercises, and optionally connect their own AI provider.

---

## Uber Translator — highlights

### Core learning
- **Dictionary & decks** — send a word in chat → auto-translate and save; `/add`, `/find`, `/delete`, `/my`
- **Spaced repetition (SRS)** — `/learn` combines flashcard review with one game task per word
- **Learned words** — after 20 correct answers a word is marked learned and excluded from drills
- **`/dontknow`** — reveal the answer and reschedule the word
- **Daily lesson** — structured session with progress bar and XP goals
- **Quiz mode** — `/quiz` for a short review session

### Practice modes
- **AI stories** — reading comprehension built from the user's study deck
- **Word Hunt** — find words in context by CEFR level
- **Placement test** — estimate CEFR level for the study language
- **Practice hub** — mixed exercises from saved vocabulary
- **Grammar tips** — contextual hints while learning

### AI (BYOK)
- **`/ai`** — examples, explanation, mnemonic, similar words, idioms, transcription
- **Bring Your Own Key** — each user picks a provider in **Settings → AI Connections**
- Supported providers: Gemini, OpenAI, Anthropic, DeepSeek, Groq, Mistral, Ollama, LM Studio

### Gamification
- **Streak & XP** — Duolingo-style daily streak, `/streak`, `/stats`
- **Daily goals** — configurable XP, words, and lessons per day
- **Hearts economy** — wrong answers cost hearts; free refill over time
- **Premium (Telegram Stars)** — unlimited hearts via in-bot shop (`XTR` payments)

### Localization
- **UI languages:** Russian, Ukrainian, English, French, Japanese, Chinese, German
- **Study languages:** same set — native ↔ target pairs configured in settings

### Operations
- **Reminders** — optional push notifications via a background worker
- **Docker** — bot + Redis + notification worker, production-ready compose file
- **Payments compliance** — `/paysupport`, `/terms` for Telegram Stars purchases

### Bot commands

| Command | Action |
|---------|--------|
| `/start` | Register and open main menu |
| `/learn`, `/game`, `/review` | Start a learning session |
| `/quiz` | Short quiz |
| `/dontknow` | Don't know (during a task) |
| `/ai` | AI hints for a word |
| `/stats`, `/streak` | Stats and streak |
| `/settings` | Languages, reminders, AI connections |
| `/paysupport` | Payment support contact |
| `/terms` | Purchase terms |
| `/help` | Help |
| `/cancel` | Cancel current action |

---

## Quick start — Uber Translator

### Requirements

- Python 3.11+
- Telegram bot token from [@BotFather](https://t.me/BotFather)

### Local run

```powershell
cd apps/bot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

copy .env.example .env
# Set BOT_TOKEN in .env

$env:PYTHONPATH = "src"
python -m main
```

Database migrations run automatically on startup. SQLite file: `apps/bot/data/vocab_bot.db`.

### Minimal `.env`

```env
BOT_TOKEN=your-telegram-bot-token
REDIS_URL=memory://
TRANSLATOR_PROVIDER=google
PAYMENT_SUPPORT_CONTACT=@your_username
```

AI keys are **not** required in `.env` — users configure AI in the bot.  
Gemini/OpenAI keys in `.env` are only used when `TRANSLATOR_PROVIDER=gemini|openai`.

### Tests

```powershell
cd apps/bot
$env:PYTHONPATH = "src"
pytest
```

### Docker (recommended for production)

```powershell
cd apps/bot
copy .env.example .env
# Set BOT_TOKEN and PAYMENT_SUPPORT_CONTACT
docker compose up --build -d
```

Services: **bot**, **redis**, **notification-worker**. SQLite persists in the `bot_data` volume.

See [apps/bot/README.md](apps/bot/README.md) for full Docker and environment documentation.

---

## Quick start — Web Translator

### Requirements

- Node.js 18+

```powershell
npm install
npm run dev
```

Open **http://127.0.0.1:5173/**

### Web app features

- Translation across 20+ languages
- Auto-detect, swap, history (localStorage)
- Light / dark / system theme
- `Ctrl+Enter` — quick translate

Default backend: [MyMemory API](https://mymemory.translated.net/) (no API key).  
Optional LibreTranslate via root `.env.example`.

```powershell
npm run build
npm run preview
```

---

## Bot architecture

Hexagonal architecture (Ports & Adapters):

```
apps/bot/src/
├── delivery/          # Telegram: handlers, keyboards, FSM, presenters, i18n
├── application/       # Use cases (Study, Dictionary, AI, Monetization…)
├── domain/            # Entities, SRS/quiz/streak/placement algorithms
├── infrastructure/    # SQLite, Redis, translators, AI providers, payments
└── di/container.py    # Dependency injection
```

**Stack:** Python 3.11 · aiogram 3 · SQLAlchemy 2 (async) · SQLite · Alembic · Redis · httpx · pydantic-settings · pytest

**Database:** 12 Alembic migrations (schema, tags, notifications, AI profiles, daily goals, placement, monetization, star payments)

---

## Repository layout

```
uber-translator/
├── apps/bot/              # Telegram Uber Translator
│   ├── src/               # Application source
│   ├── alembic/           # Database migrations
│   ├── tests/             # Unit & integration tests
│   ├── Dockerfile
│   └── docker-compose.yml
├── src/                   # React web translator
├── public/
├── package.json
└── README.md
```

---

## License

Work in progress. Clarify the license before publishing a fork.
