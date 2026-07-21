# Uber Translator

Telegram bot for vocabulary learning: personal dictionary, spaced repetition (SRS), game-like tasks, AI assistance, gamification, and Telegram Stars monetization.

## Features

### Dictionary & study flow
- Auto-translate and add words by sending text in chat
- Decks, tags, search (`/add`, `/find`, `/delete`, `/my`)
- SRS flashcards → game tasks (multiple choice, typing, context, etc.)
- `/dontknow` during a task
- Word marked **learned** after 20 correct answers
- Daily lesson with progress bar and XP tracking

### Extra practice
- **AI stories** — short stories from your study deck + comprehension questions
- **Word Hunt** — find vocabulary in context (CEFR levels A1–C2)
- **Placement test** — estimate your level in the target language
- **Practice hub** — mixed drills from saved words
- **Grammar tips** — quick hints during learning

### AI (BYOK)
- `/ai` and enrichment when adding words
- User-managed provider and API key in **Settings → AI Connections**
- Gemini, OpenAI, Anthropic, DeepSeek, Groq, Mistral, Ollama, LM Studio

### Gamification & monetization
- Streak, XP, stats, daily goals
- **Hearts** — wrong answers consume hearts; refill every 24h (or new calendar day in user timezone)
- **Shop** — buy heart packs or Premium with **Telegram Stars** (`XTR`)
- Idempotent payment fulfillment with audit log
- `/paysupport`, `/terms` for payment compliance

### Internationalization
- UI: Russian, Ukrainian, English, French, Japanese, Chinese, German
- Study languages: same set; configurable native ↔ target pair

### Infrastructure
- SQLite + Alembic (12 migrations)
- Optional Redis for FSM/cache (required in Docker Compose)
- Background notification worker for reminders

---

## Quick start (local)

```powershell
cd apps/bot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

copy .env.example .env
# BOT_TOKEN=...

$env:PYTHONPATH = "src"
python -m main
```

Windows without activating the venv:

```powershell
cd apps/bot
$env:PYTHONPATH = "src"
& .\.venv\Scripts\python.exe -m main
```

---

## Environment variables

| Variable | Description | Default |
|----------|-------------|---------|
| `BOT_TOKEN` | Telegram Bot API token | **required** |
| `DATABASE_URL` | Async SQLAlchemy URL | `sqlite+aiosqlite:///./data/vocab_bot.db` |
| `REDIS_URL` | Cache / FSM storage | `memory://` (local dev without Redis) |
| `TRANSLATOR_PROVIDER` | `google` \| `libre` \| `gemini` \| `openai` | `google` |
| `WEBHOOK_URL` | Public URL for webhook mode | empty → polling |
| `PAYMENT_SUPPORT_CONTACT` | Shown in `/paysupport` | optional |
| `AI_TIMEOUT_SEC` | User AI request timeout | `30` |
| `RUN_MIGRATIONS_ON_START` | Run Alembic on `python -m main` | `true` (set `false` in Docker) |

AI keys are **not** set in `.env` for user-facing AI — each user configures their provider in the bot.

---

## Commands

| Command | Action |
|---------|--------|
| `/start` | Main menu |
| `/learn`, `/game`, `/review` | Start learning |
| `/quiz` | Short quiz |
| `/ai examples word` | AI examples |
| `/stats`, `/streak` | Stats and streak |
| `/settings` | Settings |
| `/dontknow` | Don't know (in a task) |
| `/paysupport` | Payment support |
| `/terms` | Purchase terms |
| `/cancel` | Cancel FSM state |

---

## Architecture

```
src/
├── main.py                 # Entry point
├── config.py
├── delivery/               # aiogram handlers, FSM, keyboards, i18n, presenters
├── application/            # Services (study, dictionary, ai, monetization…)
├── domain/                 # Entities, SRS, quiz, streak, placement
├── infrastructure/         # DB, AI, translation, payments
└── di/container.py
alembic/                    # 12 migrations
tests/                      # unit + integration
```

Hexagonal Architecture (Ports & Adapters), Repository Pattern, DI Container.

---

## SRS intervals

| Successful review # | Interval |
|---------------------|----------|
| 1 | 1 day |
| 2 | 3 days |
| 3 | 7 days |
| 4 | 14 days |
| 5 | 30 days |
| 6+ | 90 days |

`Again` / `Hard` reset progress.

---

## Tests

```powershell
$env:PYTHONPATH = "src"
pytest
```

---

## Migrations

Applied automatically on startup (local). Manual run:

```powershell
$env:PYTHONPATH = "src"
alembic upgrade head
```

---

## Notification worker

```powershell
$env:PYTHONPATH = "src"
python -m notification_worker
```

In Docker this runs as a separate service.

---

## Docker

Three services: **bot**, **notification-worker**, **redis**. SQLite is stored in the `bot_data` volume.

1. Copy `.env.example` → `.env` and set at least `BOT_TOKEN` and `PAYMENT_SUPPORT_CONTACT`.
2. From `apps/bot`:

```powershell
docker compose up --build -d
```

Useful commands:

```powershell
docker compose logs -f bot            # bot logs
docker compose ps                     # status
docker compose down                   # stop
docker compose down -v                # stop and remove volumes (deletes DB)
docker compose up --build -d          # rebuild after code changes
```

Docker Compose overrides:
- `REDIS_URL=redis://redis:6379/0`
- `DATABASE_URL=sqlite+aiosqlite:///./data/vocab_bot.db`
- `RUN_MIGRATIONS_ON_START=false` (migrations run via container entrypoint)

**Polling:** leave `WEBHOOK_URL` empty.  
**Webhook:** set a public HTTPS URL and expose port `8080`.

---

## Stack

Python 3.11+ · aiogram 3 · SQLAlchemy 2 · SQLite · Alembic · Redis · httpx · pydantic-settings · pytest
