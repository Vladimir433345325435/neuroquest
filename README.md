# НейроКампус — бэкенд + бот + Mini App

Бэкенд Telegram Mini App «НейроКампус» (бывш. НейроКвест): API на FastAPI, бот на aiogram 3,
база — Supabase (Postgres), фронтенд Mini App — статичный HTML на GitHub Pages.
Стек зафиксирован решением Д8 в `ROADMAP.md`.

## Mini App (index.html)

Полноценный курс-приложение: 4 модуля × 11 тем по нейросетям (карточки-слайдер,
квизы), тренажёр промптов с оценкой, челлендж дня, квесты, достижения, рейтинг,
библиотека промптов, карта навыков (радар), сертификаты, рефералки. Прогресс —
в localStorage (`neurocampus.v1`). Интеграция с Telegram: ready/expand,
BackButton, haptic-отклик, автозаполнение имени из профиля Telegram.

## Структура

```
neuroquest/
├── index.html                  # Mini App «НейроКампус» — его отдаёт GitHub Pages
├── app/
│   ├── config.py               # настройки из .env (pydantic-settings)
│   ├── db.py                   # клиент Supabase
│   ├── main.py                 # FastAPI: /health, /api/v1/ping
│   ├── auth.py                 # валидация подписи Telegram initData (HMAC-SHA256)
│   ├── routes_users.py         # /api/v1/auth/init, /me, /onboarding
│   └── bot.py                  # aiogram 3: /start, /help, кнопка Mini App, polling
├── schema.sql                  # таблицы Supabase (применены 2026-12-09 через Management API)
├── .env.example                # образец переменных окружения
├── .env                        # реальные ключи — НЕ коммитится (в .gitignore)
└── .github/workflows/ci.yml    # автопроверка для GitHub Actions
```

## Запуск локально

```bash
cd neuroquest-backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# проверить API
uvicorn app.main:app --reload
# открыть http://127.0.0.1:8000/health

# запустить бота (в другом терминале)
python -m app.bot
```

После `/start` бот здоровается и сохраняет профиль в `profiles`
(если схема применена). Кнопка «Открыть НейроКвест» появится, когда
в `.env` будет заполнен `WEBAPP_URL` (HTTPS-адрес Mini App, W0-05).

## Статус развёртывания (2026-12-09)

1. **База:** `schema.sql` применена — все 6 таблиц в Supabase (через Management API).
2. **Mini App:** GitHub Pages включён, `WEBAPP_URL` вписан в `.env`, кнопка меню бота установлена.
3. **Репозиторий:** файлы загружаются из песочницы через git (токен основателя), CI проверяет каждую загрузку.

## Безопасность — обязательно прочитать

- `.env` с ключами исключён из git через `.gitignore`. Не переименовывай
  и не переноси ключи в другие файлы.
- `sb_secret_...` — это **service-ключ**: полный доступ к базе, только
  для сервера. Никогда не вставлять во фронтенд и не публиковать.
- Токен бота был отправлен в чат открытым текстом: в чате он считается
  скомпрометированным. После настройки сделай в BotFather `/mybots` →
  API Token → **Revoke**, выпусти новый и обнови `.env`.

## Что дальше (ROADMAP)

- W1-02: готов — вход через Telegram, онбординг, e2e 7/7 в реальной БД;
  осталось проверить кнопку бота в Telegram.
- W1-03: главный экран «Сегодня» (квест дня, стрик, кнопка «Продолжить»).
- W1-05/W1-06: слой MockEngine и квест-движок — темы из
  `НейроКвест_Учебная_программа.md` переносятся в `quests.task_spec`.
- W1-11: платежи Stars (триал 7 дней → подписка 250/2000).
