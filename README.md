# Uber Translator

Монорепозиторий с двумя приложениями:

| Компонент | Описание |
|-----------|----------|
| **[Vocab Bot](apps/bot/)** | Telegram-бот для изучения иностранных слов (SRS, задания, AI, streak) |
| **Web Translator** | Веб-переводчик на React (Vite) |

Основной продукт — **Telegram-бот**. Пользователь добавляет слова, повторяет их по расписанию, проходит интерактивные задания и подключает свой AI через настройки бота.

---

## Vocab Bot — возможности

- **Словарь и колоды** — отправка слова в чат → авто-перевод и сохранение; `/add`, `/find`, `/delete`, `/my`
- **Обучение** (`/learn`) — повторение карточек (SRS) + игровые задания (1 задание на слово)
- **Выученные слова** — после 20 правильных ответов слово исключается из заданий
- **`/dontknow`** — показать ответ и поставить слово на повтор
- **AI** (`/ai`) — примеры, объяснение, мнемоника, похожие слова, идиомы, транскрипция
- **AI BYOK** — каждый пользователь сам выбирает провайдера в **⚙️ → 🤖 Подключения AI** (Gemini, OpenAI, Claude, DeepSeek, Groq, Mistral, Ollama, LM Studio)
- **Streak и XP** — серия дней (Duolingo-style), `/streak`, `/stats`
- **Напоминания** — push о словах к повторению (отдельный worker)

### Команды бота

| Команда | Действие |
|---------|----------|
| `/start` | Регистрация и главное меню |
| `/learn` | Начать обучение (повторение + задания) |
| `/dontknow` | Не знаю ответ (во время задания) |
| `/ai` | AI-подсказки для слова |
| `/stats`, `/streak` | Статистика и серия дней |
| `/settings` | Языки, напоминания, подключения AI |
| `/help` | Справка |

---

## Быстрый старт — Telegram-бот

### Требования

- Python 3.11+
- Токен бота от [@BotFather](https://t.me/BotFather)

### Установка и запуск

```powershell
cd apps/bot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

copy .env.example .env
# Укажите BOT_TOKEN в .env

$env:PYTHONPATH = "src"
python -m main
```

Миграции БД применяются автоматически при старте. База: `apps/bot/data/vocab_bot.db`.

### Минимальный `.env` для бота

```env
BOT_TOKEN=your-telegram-bot-token
REDIS_URL=memory://
TRANSLATOR_PROVIDER=google
```

Ключи AI **не нужны** в `.env` — пользователи настраивают AI сами в боте.  
Ключи Gemini/OpenAI в `.env` используются только если `TRANSLATOR_PROVIDER=gemini|openai`.

### Тесты

```powershell
cd apps/bot
$env:PYTHONPATH = "src"
pytest
```

### Docker

```powershell
cd apps/bot
docker compose up --build
```

Подробнее: [apps/bot/README.md](apps/bot/README.md)

---

## Быстрый старт — Web Translator

### Требования

- Node.js 18+

```powershell
cd C:\Users\Dimovitus\Projects\uber-translator
npm install
npm run dev
```

Откройте **http://127.0.0.1:5173/**

### Возможности веб-приложения

- Перевод между 20+ языками
- Автоопределение языка, swap, история (localStorage)
- Светлая / тёмная / системная тема
- `Ctrl+Enter` — быстрый перевод

По умолчанию — [MyMemory API](https://mymemory.translated.net/) без ключей.  
Опционально LibreTranslate через `.env` (см. `.env.example` в корне).

```powershell
npm run build
npm run preview
```

---

## Архитектура бота

Гексагональная архитектура (Ports & Adapters):

```
apps/bot/src/
├── delivery/          # Telegram: handlers, keyboards, FSM, presenters
├── application/       # Use cases (Study, Dictionary, AI, Settings…)
├── domain/            # Entities, SRS/quiz/streak algorithms
├── infrastructure/    # SQLite, translators, AI providers
└── di/container.py    # DI wiring
```

**Стек:** Python 3.11 · aiogram 3 · SQLAlchemy 2 (async) · SQLite · Alembic · httpx · pydantic-settings · pytest

---

## Структура репозитория

```
uber-translator/
├── apps/bot/          # Telegram-бот Vocab Bot
├── src/               # React web translator
├── public/
├── package.json       # Web frontend
└── README.md
```

---

## Лицензия

Проект в разработке. Уточните лицензию перед публикацией форка.
