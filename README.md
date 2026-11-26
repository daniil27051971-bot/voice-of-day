# Голос дня (Voice of the Day)

Full-stack учебный проект для портфолио: **один вопрос в день, один голос на
пользователя, результаты после голосования**. Архив, серия ежедневных голосов,
достижения, предложения вопросов и административная панель.

## Возможности

- Вопрос дня с 2–4 вариантами; результаты скрыты до голоса, у завершённых
  вопросов открыты всем.
- Регистрация и вход по email/паролю, JWT access в памяти, refresh в
  HttpOnly-cookie с ротацией и защитой от повторного использования.
- Серия, пропуски, «против большинства», история голосов и достижения.
- Архив с фильтрами и пагинацией.
- Предложения вопросов и обратная связь после голосования.
- Админ-панель: вопросы, категории, модерация предложений, пользователи,
  аналитика и оценки.
- Тёмный адаптивный интерфейс, состояния loading/empty/error/success.

## Стек

- **Frontend:** React 19, JavaScript, Vite, React Router, Tailwind CSS, Axios.
- **Backend:** Python, FastAPI, SQLAlchemy 2.0 (sync), psycopg 3, Alembic,
  Pydantic v2, PostgreSQL, PyJWT, pwdlib + Argon2, slowapi.
- **Инфраструктура:** Docker, Docker Compose (db + backend + frontend), Git.

## Скриншоты

| Вопрос дня | Архив |
|---|---|
| ![Вопрос дня](docs/screenshots/home.png) | ![Архив](docs/screenshots/archive.png) |

| Профиль | Админ-панель |
|---|---|
| ![Профиль](docs/screenshots/profile.png) | ![Админ-панель](docs/screenshots/admin.png) |

## Быстрый старт

```bash
cp .env.example .env
docker compose up --build
```

| Что | Адрес |
|---|---|
| Приложение | http://localhost:5173 |
| API | http://localhost:8000/api/health |
| Swagger UI | http://localhost:8000/api/docs |

Миграции применяются автоматически при старте backend. В dev frontend
работает через Vite dev-server и проксирует `/api` на backend. Приложение
использует UTC; «сегодня» определяется на backend.

### Демо-данные

```bash
# 6 категорий, 6 достижений и 62 вопроса (только dev/test)
docker compose exec backend python -m app.cli seed

# 25 демо-пользователей и детерминированные голоса (только dev/test)
# в .env должен быть задан DEMO_PASSWORD
docker compose exec backend python -m app.cli seed-demo

# справочник достижений (безопасно в production)
docker compose exec backend python -m app.cli seed-reference
```

`seed` и `seed-demo` отказываются работать при `APP_ENV=production`.

### Администратор

```bash
docker compose exec backend python -m app.cli create-admin \
  --email admin@example.com --username admin
```

Пароль вводится интерактивно и не попадает в логи. Существующего пользователя
можно обновить флагом `--force`. После входа панель доступна по `/admin`.

## Проверки

```bash
# backend: pytest на настоящей PostgreSQL (voice_test)
docker compose exec backend pytest

# миграции и проверка расхождения схемы
docker compose exec backend alembic upgrade head
docker compose exec backend alembic check

# frontend
docker compose exec frontend npm run lint
docker compose exec frontend npm run build
docker compose exec frontend npm test
```

`npm test` проверяет single-flight и повтор refresh-запроса
(`frontend/src/api/refreshFlow.test.js`, встроенный `node:test`).

## Структура

```
backend/
  app/
    api/          HTTP-роутеры и зависимости
    core/         конфиг, ошибки, время, безопасность, rate limiting
    db/           MetaData и Session
    models/       SQLAlchemy 2.0
    schemas/      Pydantic v2
    services/     бизнес-логика
    seed/         данные и runner
  alembic/        миграции 0001 (baseline) и 0002 (схема)
  tests/          unit, db, api (PostgreSQL)
frontend/
  src/
    api/          единственный слой HTTP-запросов
    components/   ui, layout, question, archive, profile, suggestions, admin
    context/      AuthProvider и useAuth
    hooks/        useAsync, usePageTitle
    pages/        публичные и /admin/*
    utils/        форматирование, ошибки, валидация
docs/             ТЗ, БД, API, архитектура, этапы, разработка
```

## Этапы

- [x] Этап 1 — инфраструктура, Docker Compose, health, тестовая база
- [x] Этап 2 — frontend и дизайн
- [x] Этап 3 — схема БД, миграция, seed
- [x] Этап 4 — авторизация, refresh-ротация, rate limiting
- [x] Этап 5 — вопрос дня, голосование, результаты
- [x] Этап 6 — архив и категории
- [x] Этап 7 — серия, статистика, достижения
- [x] Этап 8 — предложения и обратная связь
- [x] Этап 9 — админ-панель и аналитика
- [x] Этап 10 — аудит, документация, финальные проверки

`frontend/src/mocks` удалён: все экраны работают с реальным API.

## Переменные окружения

Шаблон — `.env.example`. Файл `.env` не коммитится. В production обязательно
задайте уникальный `JWT_SECRET_KEY`, `COOKIE_SECURE=true` и реальные
`ALLOWED_ORIGINS`; `seed`, `seed-demo` и Swagger при `APP_ENV=production`
отключены.

## Документация

- [docs/TZ.md](docs/TZ.md) — продукт, правила, алгоритмы.
- [docs/DATABASE.md](docs/DATABASE.md) — схема и ограничения.
- [docs/API.md](docs/API.md) — контракт endpoints.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — структура и решения.
- [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) — команды разработки.
