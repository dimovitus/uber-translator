# Uber Translator

Современный веб-переводчик текста с автоопределением языка, историей переводов и тёмной темой.

## Возможности

- Перевод текста между 20+ языками (RU, EN, DE, FR, ES, ZH, JA и др.)
- Автоопределение исходного языка
- Обмен языков и текстов одной кнопкой
- История последних 20 переводов (localStorage)
- Копирование результата в буфер обмена
- Светлая / тёмная / системная тема
- Горячая клавиша `Ctrl+Enter` для быстрого перевода

## Требования

- [Node.js](https://nodejs.org/) 18+ и npm  
  *(В проекте также есть portable Node в `.tools/node` — см. «Запуск» ниже.)*

## Запуск

### Вариант A — если Node.js установлен глобально

```bash
cd C:\Users\Dimovitus\Projects\uber-translator
npm install
npm run dev
```

### Вариант B — portable Node (уже в проекте)

```powershell
cd C:\Users\Dimovitus\Projects\uber-translator
$env:Path = ".\.tools\node;" + $env:Path
npm install   # только первый раз
npm run dev
```

Откройте в браузере: **http://127.0.0.1:5173/** или **http://localhost:5173/**

> Ошибка `-102` / «Connection refused» означает, что dev-сервер не запущен. Сначала выполните `npm run dev` и оставьте терминал открытым.

## Настройка API

По умолчанию используется бесплатный [MyMemory Translation API](https://mymemory.translated.net/) — работает без регистрации и API-ключей.

Для более качественного перевода через [LibreTranslate](https://libretranslate.com):

1. Получите API key на https://portal.libretranslate.com
2. Скопируйте `.env.example` в `.env`
3. Укажите ключ (и при необходимости свой URL):

```env
VITE_LIBRETRANSLATE_URL=https://libretranslate.com
VITE_LIBRETRANSLATE_API_KEY=your-api-key
```

## Сборка

```bash
npm run build
npm run preview
```

> **Примечание:** в production-сборке прокси Vite не работает. Для деплоя настройте reverse proxy к LibreTranslate или добавьте серверный endpoint.

## Стек

- Vite + React + TypeScript
- Tailwind CSS v4
- MyMemory API (по умолчанию) / LibreTranslate (с API key)
