# Vocab Bot

Telegram-бот для изучения иностранных слов.

## Архитектура

Hexagonal Architecture (Ports & Adapters):

```
src/
├── main.py
├── config.py                # pydantic-settings
├── delivery/                # Telegram (не реализован)
├── application/             # Use cases (stubs)
├── domain/                  # Entities + ports
├── infrastructure/
│   ├── logging/             # structured logger (text/json)
│   ├── persistence/
│   │   ├── database.py      # async engine + session factory
│   │   ├── mappers.py       # ORM ↔ entity
│   │   ├── schema/          # SQLAlchemy models
│   │   └── repositories/    # SQLite implementations
│   ├── cache/               # stub
│   ├── queue/               # stub
│   └── translation/         # stub
├── di/container.py
└── shared/
alembic/                     # migrations
tests/
```

## Требования

- Python 3.11+

## Быстрый старт

### 1. Установка

```powershell
cd apps/bot
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Конфигурация

```powershell
copy .env.example .env
# BOT_TOKEN нужен для запуска Telegram-бота (delivery layer)
```

### 3. Миграции

```powershell
$env:PYTHONPATH = "src"
alembic upgrade head
```

База создаётся в `./data/vocab_bot.db`.

### 4. Тесты

```powershell
$env:PYTHONPATH = "src"
pytest
```

### 5. Docker (опционально)

```powershell
docker compose up --build
```

## Переменные окружения

| Переменная | Описание | По умолчанию |
|------------|----------|--------------|
| `BOT_TOKEN` | Telegram Bot API token | **обязательно** (для bot entrypoint) |
| `DATABASE_URL` | Async SQLAlchemy URL | `sqlite+aiosqlite:///./data/vocab_bot.db` |
| `DATABASE_ECHO` | Логировать SQL | `false` |
| `LOG_LEVEL` | Уровень логирования | `INFO` |
| `LOG_FORMAT` | `text` или `json` | `text` |
| `REDIS_URL` | Redis (stub) | `redis://localhost:6379/0` |

## Infrastructure — что реализовано

- [x] **Settings** — pydantic-settings, SQLite по умолчанию
- [x] **Logger** — text/json формат, `setup_logging()`, `get_logger()`
- [x] **Database** — SQLAlchemy 2.0 async engine, aiosqlite, PRAGMA foreign_keys
- [x] **Models** — users, decks, cards, card_progress, study_sessions, review_logs
- [x] **Mappers** — ORM ↔ domain entities
- [x] **Repositories** — 8 реализаций (Repository Pattern)
- [x] **Alembic** — initial migration `001_initial_schema`
- [x] **Integration tests** — repositories на in-memory SQLite

## Telegram layer — что реализовано

- [x] `/start` — регистрация + приветствие + главное меню
- [x] `/menu` — вернуться в главное меню
- [x] `/cancel` — сброс FSM
- [x] **Главное меню** — inline-клавиатура (5 кнопок)
- [x] **FSM** — `AddWordStates`, `CreateDeckStates` (MemoryStorage)
- [x] **Middleware** — logging, rate limit, auth, DI container
- [x] **Errors** — global error handler (`RateLimitExceeded`, `BotError`, fallback)

### Команды

| Команда | Действие |
|---------|----------|
| `/start` | Регистрация / вход, главное меню |
| `/menu` | Главное меню |
| `/cancel` | Отмена текущего FSM-состояния |

### Middleware (порядок выполнения)

1. `LoggingMiddleware` — лог входящих updates
2. `RateLimitMiddleware` — 30 req/min (in-memory)
3. `AuthMiddleware` — `get_or_create`, inject `user` + `is_new_user`
4. `ContainerMiddleware` — inject DI container

## Translation — что реализовано

- [x] **`Translator`** — абстрактный базовый класс
- [x] **`GoogleTranslator`** — рабочий адаптер (Google Translate via httpx)
- [x] **`LibreTranslator`** — stub
- [x] **`GeminiTranslator`** — stub
- [x] **`OpenAITranslator`** — stub
- [x] **`TranslationService`** — translate + in-memory cache
- [x] **Factory** — `create_translator(settings)` → активный провайдер

### Конфигурация

```env
TRANSLATOR_PROVIDER=google   # google | libre | gemini | openai
TRANSLATOR_TIMEOUT_SEC=10
TRANSLATOR_CACHE_TTL_SEC=86400
```

### Использование

```python
result = await container.translation_service.translate_with_cache("hello", "auto", "ru")
# result.translation → "привет"
```

## Repository Pattern

| Port | Implementation |
|------|----------------|
| `IUserRepository` | `UserRepository` |
| `IUserSettingsRepository` | `UserSettingsRepository` |
| `IUserStatsRepository` | `UserStatsRepository` |
| `IDeckRepository` | `DeckRepository` |
| `ICardRepository` | `CardRepository` |
| `ICardProgressRepository` | `CardProgressRepository` |
| `IReviewLogRepository` | `ReviewLogRepository` |
| `IStudySessionRepository` | `StudySessionRepository` |

## Alembic

```powershell
# создать новую миграцию (после изменения models)
alembic revision --autogenerate -m "describe change"

# применить
alembic upgrade head

# откат
alembic downgrade -1
```

## Что дальше

- [ ] Deck / Card Telegram handlers
- [ ] Redis session store (production FSM)

## Dictionary — что реализовано

- [x] **`DictionaryService`** — add, get, list, delete, search
- [x] **Tags** — add, remove, list, filter by tag
- [x] **Auto-translate** — через `TranslationService` при добавлении без перевода
- [x] **Default deck** — «Мой словарь» создаётся автоматически
- [x] **Migration** — `002_add_tags` (tags + card_tags)

### API

```python
entry = await container.dictionary_service.add_word(
    user_id, "hello", tags=["basics"]
)
words = await container.dictionary_service.list_words(user_id, tag="basics")
results = await container.dictionary_service.search(user_id, "hel")
await container.dictionary_service.delete_word(user_id, entry.id)
```

## Review Engine — что реализовано

- [x] **`ReviewEngine`** — чистый алгоритм (domain)
- [x] **`ReviewEngineService`** — review слова + persist progress
- [x] **Интервалы** — 1 → 3 → 7 → 14 → 30 → 90 дней
- [x] **Grades** — `AGAIN/HARD` сброс, `GOOD/EASY` — следующий шаг

### Алгоритм

| Успешный review # | Следующий интервал |
|---|---|
| 1 | 1 день |
| 2 | 3 дня |
| 3 | 7 дней |
| 4 | 14 дней |
| 5 | 30 дней |
| 6+ | 90 дней |

При `AGAIN` / `HARD` — сброс на 1 день, `repetitions = 0`.

### API

```python
schedule = await container.review_engine_service.review_word(
    user_id, word_id, grade=ReviewGrade.GOOD
)
# schedule.due_at — следующая дата повторения
# schedule.interval_days — через сколько дней
```

## Quiz Engine — что реализовано

- [x] **`QuizEngine`** — генерация заданий из списка слов (domain)
- [x] **`QuizEngineService`** — create quiz + grade answers
- [x] **Типы** — multiple choice, typing, reverse, audio, context

### Типы заданий

| Тип | Prompt | Ответ |
|-----|--------|-------|
| `multiple_choice` | term | выбор translation из 4 вариантов |
| `typing` | term | ввод translation |
| `reverse_translation` | translation | ввод term |
| `audio` | audio_url / term | ввод translation |
| `context` | предложение с `____` | ввод пропущенного слова |

### API

```python
from domain.value_objects.quiz import QuizType

words = await container.dictionary_service.list_words(user_id)

session = container.quiz_engine_service.create_quiz(
    words,
    [QuizType.MULTIPLE_CHOICE, QuizType.TYPING],
    count=10,
)

for task in session.tasks:
    result = container.quiz_engine_service.grade_answer(task, user_input)
    # result.is_correct
```

## Notification Engine — что реализовано

- [x] **`NotificationEngine`** — timezone logic, reminder window (domain)
- [x] **`NotificationEngineService`** — daily checks + dedup + send
- [x] **`NotificationScheduler`** — periodic async scheduler
- [x] **`notification_worker.py`** — отдельный worker process
- [x] **Migration** — `003_add_notification_logs`, `reminder_time` in settings

### Как работает

1. Scheduler каждые `NOTIFICATION_SCHEDULER_INTERVAL_SEC` секунд вызывает `run_daily_check()`
2. Для каждого пользователя с `reminders_enabled=True`:
   - Конвертирует UTC → `settings.timezone`
   - Проверяет, наступило ли `reminder_time` (± window)
   - Пропускает, если уже отправлено сегодня (`notification_logs`)
   - Считает due cards, формирует и отправляет reminder

### API

```python
result = await container.notification_engine_service.run_daily_check()
# result.sent_notifications, result.notifications

preview = await container.notification_engine_service.preview_reminder(user_id)
```

### Worker

```powershell
$env:PYTHONPATH = "src"
python -m notification_worker
```

## AI Engine — что реализовано

- [x] **`AIProvider`** — абстрактный интерфейс (5 методов)
- [x] **`GeminiAIProvider`** — рабочая реализация через Gemini API
- [x] **`OpenAIAIProvider`** — stub
- [x] **`AIEngineService`** — application layer

### Методы

| Метод | Возвращает |
|-------|------------|
| `examples()` | 3 example sentences |
| `explanation()` | краткое объяснение слова |
| `mnemonic()` | мнемоническая подсказка |
| `similar_words()` | 5 похожих слов |
| `idioms()` | idiom + meaning |

### API

```python
from domain.entities import AIWordContext

word = AIWordContext(term="hello", translation="привет", source_lang="en", target_lang="ru")

examples = await container.ai_engine_service.examples(word)
explanation = await container.ai_engine_service.explanation(word)
mnemonic = await container.ai_engine_service.mnemonic(word)
similar = await container.ai_engine_service.similar_words(word)
idioms = await container.ai_engine_service.idioms(word)
```

### Конфигурация

```env
AI_PROVIDER=gemini
AI_TIMEOUT_SEC=30
GEMINI_API_KEY=your-key
GEMINI_MODEL=gemini-2.0-flash
```

## Dashboard — что реализовано

- [x] **`DashboardService`** — read-only analytics backend
- [x] **`DashboardRepository`** — SQL-агрегации по `review_logs`, `card_progress`, `study_sessions`
- [x] **`DashboardEngine`** — pure logic для streak-календаря и chart series

### Методы

| Метод | Возвращает |
|-------|------------|
| `statistics()` | streak, XP, cards, due, accuracy 7d |
| `streak()` | current/longest streak + calendar heatmap |
| `retention()` | retention rate, lapse rate, state distribution |
| `errors()` | problem cards (lapses + error rate) |
| `charts()` | activity, grade/state distribution, trends |

### API

```python
stats = await container.dashboard_service.statistics(user_id)
streak = await container.dashboard_service.streak(user_id, days=90)
retention = await container.dashboard_service.retention(user_id)
errors = await container.dashboard_service.errors(user_id, limit=20)
charts = await container.dashboard_service.charts(user_id, days=30)
```

Данные chart-ready: `charts.activity`, `charts.reviews_trend`, `charts.accuracy_trend`.
