# Vocab Bot

Telegram-бот для изучения иностранных слов: личный словарь, интервальное повторение (SRS), игровые задания, AI-подсказки и геймификация.

## Возможности

- Авто-перевод и добавление слов (просто отправьте слово в чат)
- Колоды, теги, поиск
- Обучение: SRS-карточки → задания (multiple choice, ввод, контекст…)
- `/dontknow` во время задания
- Слово «выучено» после 20 правильных ответов
- AI (`/ai`) и примеры при добавлении слова
- **Подключения AI** — пользователь сам выбирает провайдера и API-ключ (BYOK)
- Streak, XP, статистика, напоминания

## Быстрый старт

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

Windows (без activate):

```powershell
cd apps/bot
$env:PYTHONPATH = "src"
& .\.venv\Scripts\python.exe -m main
```

## Переменные окружения

| Переменная | Описание | По умолчанию |
|------------|----------|--------------|
| `BOT_TOKEN` | Telegram Bot API token | **обязательно** |
| `DATABASE_URL` | Async SQLAlchemy URL | `sqlite+aiosqlite:///./data/vocab_bot.db` |
| `REDIS_URL` | Кэш / FSM | `memory://` (без Redis) |
| `TRANSLATOR_PROVIDER` | `google` \| `libre` \| `gemini` \| `openai` | `google` |
| `AI_TIMEOUT_SEC` | Таймаут AI-запросов пользователя | `30` |

AI-ключи **не задаются** в `.env` — каждый пользователь настраивает провайдера в боте: **⚙️ Настройки → 🤖 Подключения AI**.

Поддерживаемые AI: Gemini, OpenAI, Anthropic, DeepSeek, Groq, Mistral, Ollama, LM Studio.

## Команды

| Команда | Действие |
|---------|----------|
| `/start` | Главное меню |
| `/learn` | Обучение (повторение + задания) |
| `/quiz` | Короткая викторина |
| `/ai examples слово` | AI-примеры |
| `/stats`, `/streak` | Статистика, серия |
| `/settings` | Настройки |
| `/dontknow` | Не знаю (в задании) |
| `/cancel` | Отмена FSM |

## Архитектура

```
src/
├── main.py                 # Entry point + auto-migrations
├── config.py
├── delivery/               # aiogram handlers, FSM, keyboards
├── application/            # Services (study, dictionary, ai…)
├── domain/                 # Entities, SRS, quiz, streak
├── infrastructure/         # DB, AI, translation
└── di/container.py
alembic/                    # 8 migrations
tests/                      # unit + integration
```

Hexagonal Architecture (Ports & Adapters), Repository Pattern, DI Container.

## SRS (интервалы)

| Успешное повторение # | Интервал |
|----------------------|----------|
| 1 | 1 день |
| 2 | 3 дня |
| 3 | 7 дней |
| 4 | 14 дней |
| 5 | 30 дней |
| 6+ | 90 дней |

`Again` / `Hard` — сброс прогресса.

## Тесты

```powershell
$env:PYTHONPATH = "src"
pytest
```

## Миграции (вручную)

```powershell
$env:PYTHONPATH = "src"
alembic upgrade head
```

При старте бота миграции также применяются автоматически.

## Worker уведомлений

```powershell
$env:PYTHONPATH = "src"
python -m notification_worker
```

## Docker

```powershell
docker compose up --build
```

## Стек

Python 3.11+ · aiogram 3 · SQLAlchemy 2 · SQLite · Alembic · httpx · pydantic-settings · pytest
