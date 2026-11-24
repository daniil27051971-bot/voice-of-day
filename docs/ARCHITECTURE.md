# Архитектура — «Голос дня»

## 1. Обзор

```mermaid
flowchart LR
    Browser[Браузер] -->|":5173"| Vite["frontend (Vite dev server)"]
    Vite -->|"/api/* proxy"| API["backend (FastAPI + Uvicorn)"]
    API -->|"SQLAlchemy sync, psycopg 3"| DB[("PostgreSQL")]
    Tests["pytest"] --> DB2[("voice_test")]
    DB --- DB2
```

- Браузер работает с одним origin (`localhost:5173`): запросы `/api/*` проксирует Vite. Благодаря этому cookie с `SameSite=Strict` работает без CORS-обходов.
- Backend доступен и напрямую (`localhost:8000`, Swagger — `/api/docs`).
- Две базы в одном контейнере PostgreSQL: `voice` и `voice_test`.

## 2. Docker Compose (Этап 1)

| Сервис | Образ/сборка | Порт | Особенности |
|---|---|---|---|
| `db` | `postgres` | 5432 (только на 127.0.0.1) | healthcheck `pg_isready`; init-скрипт создаёт `voice_test`; volume с данными |
| `backend` | `backend/Dockerfile` | 8000 | `depends_on: db (healthy)`; старт: `alembic upgrade head`, затем `uvicorn --reload`; healthcheck `GET /api/health/ready`; код монтируется для hot-reload |
| `frontend` | `frontend/Dockerfile` | 5173 | Vite dev server; `VITE_PROXY_TARGET=http://backend:8000`; `depends_on: backend (healthy)` |

Конфигурация — `.env` (шаблон `.env.example`, реальный `.env` не коммитится). Production-развёртывание вне MVP.

## 3. Backend

### 3.1. Структура

```
backend/
├── Dockerfile
├── requirements.txt / requirements-dev.txt
├── alembic.ini
├── alembic/versions/
├── app/
│   ├── main.py              # создание приложения, middleware, роутеры, обработчики ошибок
│   ├── cli.py               # seed (dev/test), seed-reference, seed-demo (dev/test), create-admin (argparse)
│   ├── core/
│   │   ├── config.py        # Settings (pydantic-settings)
│   │   ├── security.py      # Argon2 (pwdlib), JWT (PyJWT), хеш refresh-токена
│   │   ├── errors.py        # AppError + обработчики → единый формат
│   │   ├── rate_limit.py    # slowapi
│   │   └── clock.py         # today_utc(), now_utc(), зависимость get_today (подменяются в тестах)
│   ├── db/                  # base.py (MetaData + naming_convention), session.py
│   ├── models/              # SQLAlchemy 2.0 (Mapped[], mapped_column)
│   ├── schemas/             # Pydantic (extra="forbid")
│   ├── api/
│   │   ├── deps.py          # get_db, get_current_user, get_current_user_optional, require_admin
│   │   ├── health.py, auth.py, questions.py, categories.py, users.py, suggestions.py, feedback.py
│   │   └── admin/           # questions.py, categories.py, suggestions.py, users.py, analytics.py
│   ├── services/            # бизнес-логика
│   └── seed/                # данные и раннер
└── tests/                   # conftest.py, unit/, db/, api/
```

### 3.2. Слои

| Слой | Ответственность | Нельзя |
|---|---|---|
| `api/` | HTTP: парсинг, зависимости, вызов сервиса, статус-коды | бизнес-правила, SQL |
| `schemas/` | валидация входа и форма выхода | обращаться к БД |
| `services/` | правила, транзакции, запросы | знать про HTTP/FastAPI |
| `models/` | таблицы, связи, ограничения | логика |
| `core/` | настройки, безопасность, ошибки, время | |

Сервисы принимают `Session` и явные параметры (в том числе `today`), а не вызывают `datetime.now()`. Транзакцией управляет слой `api` (зависимость `get_db`): commit при успехе, rollback при исключении.

### 3.3. Ключевые сервисы и этап появления

| Модуль | Содержание | Этап |
|---|---|---|
| `core/errors`, `core/clock`, `core/config` | инфраструктура | 1 |
| `seed/` | `seed` (dev/test: категории, достижения, вопросы); `seed-reference` (достижения, безопасно в production) | 3 |
| `auth_service`, `core/security`, `core/rate_limit` | регистрация, логин, ротация, лимиты | 4 |
| `results_service` | `compute_percentages` (чистая), `build_results`, `build_results_batch` (один GROUP BY) | 5 |
| `question_service` | видимость, поиск по slug, сегодняшний вопрос | 5 |
| `vote_service` | окно голосования, вставка, перехват `IntegrityError` | 5 |
| `archive_service` | фильтры, пагинация, окно 60 дней | 6 |
| `streak_service` | `calculate_streaks` (чистая) | 7 |
| `majority` (в `results_service`) | `leaders`, `is_against_majority` | 5 (функции), 7 (подсчёт для профиля) |
| `stats_service`, `achievement_service` | статистика профиля, `evaluate_achievements` | 7 |
| `suggestion_service`, `feedback_service` | предложения и оценки | 8 |
| `admin_question_service`, `admin_category_service`, `moderation_service`, `admin_user_service`, `analytics_service` | админ-логика | 9 |

### 3.4. Обработка ошибок

Сервисы бросают `AppError(code, message, status_code, details)`. Обработчики в `main.py` превращают в формат из `API.md` §1.1: `AppError`, `RequestValidationError` (→ 422 `validation_error`), `RateLimitExceeded` (→ 429), неожиданные исключения (→ 500 `internal_error`, без трассировки в ответе, детали в лог без секретов).

### 3.5. Авторизация

```mermaid
sequenceDiagram
    participant FE as Frontend
    participant API as Backend
    participant DB as PostgreSQL
    FE->>API: POST /auth/login
    API->>DB: сохранить refresh (hash, family_id)
    API-->>FE: access_token (JSON) + Set-Cookie refresh (HttpOnly)
    FE->>API: GET /... Authorization: Bearer access
    API-->>FE: 401 token_expired
    FE->>API: POST /auth/refresh (cookie)
    API->>DB: отозвать старый, создать новый (та же family)
    API-->>FE: новый access + новая cookie
    FE->>API: повтор исходного запроса
```

- Access JWT: claims `sub`, `type=access`, `iat`, `exp`. Refresh JWT: `sub`, `type=refresh`, `jti`, `fam`, `iat`, `exp`. Декодирование: фиксированный список алгоритмов, обязательные `exp`, `sub`, `type`.
- Роль берётся из БД на каждый запрос (не из токена): смена роли действует сразу.
- Логин неизвестного email выполняет фиктивную проверку хеша (выравнивание времени ответа).
- `get_current_user_optional` возвращает `None` для гостя и для невалидного/просроченного токена на публичных endpoints.
- Создание администратора — `app.cli create-admin`: пароль запрашивается через `getpass`, повторно подтверждается, не передаётся аргументом и не логируется.
- **Origin:** зависимость проверки `Origin` стоит на `login`, `refresh` и `logout` (login тоже устанавливает refresh-cookie). Отсутствующий или не входящий в `ALLOWED_ORIGINS` `Origin` → 403 `forbidden_origin` до разбора тела и учётных данных.
- **Кэширование:** `Cache-Control: no-store` добавляется ко всем ответам `/api/auth/*`, включая ошибки.
- **Cookie:** `Set-Cookie` выставляется только в успешных login/refresh и очищается только успешным logout; обработчики ошибок cookie не трогают.
- **Атомарная ротация:** отзыв использованного refresh-токена — условное обновление («отозвать, только если ещё не отозван») с проверкой числа затронутых строк. Выигравший запрос выдаёт новый токен. Порядок проверок refresh: нет cookie, неверная подпись или тип, неизвестный или просроченный токен → 401 `invalid_refresh_token`; токен уже отозван не более 10 секунд назад (время из `core/clock`) → 401 `refresh_race` без отзыва семьи и без выдачи нового токена; отозван раньше → отзыв всей семьи и 401 `refresh_token_reused`. Проигравший параллельный запрос попадает в ветку `refresh_race`.

### 3.6. Голосование

```mermaid
sequenceDiagram
    participant FE as Frontend
    participant API as vote endpoint
    participant S as vote_service
    participant DB as PostgreSQL
    FE->>API: POST /questions/{id}/vote {option_id}
    API->>S: vote(user, question_id, option_id, today)
    S->>DB: вопрос published и publish_date <= today?
    S-->>API: 404 / 409 voting_closed
    S->>DB: вариант принадлежит вопросу?
    S-->>API: 422 invalid_option
    S->>DB: INSERT vote
    DB-->>S: ok / IntegrityError(uq_votes_user_question)
    S-->>API: 409 already_voted
    S->>DB: build_results(question, user)
    API-->>FE: 201 {results}
```

Составной FK в БД — страховка: даже при ошибке в сервисе голос за чужой вариант записать невозможно.

### 3.7. Результаты

`build_results` и `build_results_batch` — единственные места, где считаются проценты и лидеры. Архив, страница вопроса, ответ на голосование и админ-детали используют их. `compute_percentages` — чистая функция (метод наибольшего остатка). Для списков используется один запрос `GROUP BY option_id` на страницу (число SQL-запросов не зависит от размера страницы).

### 3.8. Время

`today_utc()` — единственный источник «сегодня». API получает его зависимостью `get_today`; тесты подменяют (`app.dependency_overrides`) и проверяют границы дней без ожидания. Фоновых задач нет: видимость вопроса — функция `(status, publish_date, today)`.

### 3.9. Тестовая архитектура

- `TEST_DATABASE_URL` → база `voice_test`; `conftest.py` создаёт её при отсутствии и один раз за сессию выполняет `alembic upgrade head`.
- Изоляция тестов: транзакция на тест с откатом либо `TRUNCATE`; тесты конкурентности (два одновременных голоса) используют отдельные соединения и чистят данные.
- `RATE_LIMIT_ENABLED=false` по умолчанию; тесты лимитов включают его.
- Тесты refresh: на реальной PostgreSQL, с параллельными запросами на отдельных соединениях и подменяемыми часами (`now_utc`); отдельно проверяется применение двух ответов к cookie-jar клиента в обоих порядках.
- Типы тестов: `unit/` (чистые функции: проценты, лидеры, серия), `db/` (ограничения), `api/` (HTTPX + TestClient, права, ошибки).
- Тесты запускаются в контейнере: `docker compose exec backend pytest`.

## 4. Frontend

### 4.1. Структура

```
frontend/
├── Dockerfile, package.json, vite.config.js (proxy /api), tailwind config, eslint config
└── src/
    ├── main.jsx, App.jsx, routes.jsx
    ├── api/            # client.js (Axios + interceptors), tokenStore.js, refreshFlow.js (+ refreshFlow.test.js), authApi.js,
    │                   # questionsApi.js, archiveApi.js, categoriesApi.js, usersApi.js,
    │                   # suggestionsApi.js, feedbackApi.js, adminApi.js
    ├── mocks/          # ТОЛЬКО Этап 2; удаляется по мере подключения API; на Этапе 10 отсутствует
    ├── context/        # AuthContext.jsx
    ├── hooks/          # useAsync, useQuestion, …
    ├── components/
    │   ├── ui/         # Button, Card, Spinner, EmptyState, ErrorState, Toast, Pagination, ConfirmDialog
    │   ├── layout/     # Navbar, Footer, AdminLayout, ProtectedRoute, AdminRoute
    │   ├── question/   # QuestionCard, OptionList, VoteButton, ResultsBars, GuestPrompt, FeedbackForm, ShareButton
    │   ├── archive/    # ArchiveFilters, ArchiveCard
    │   ├── profile/    # ProfileHeader, StatsGrid, VoteHistory, AchievementsGrid, MySuggestions, StreakBadge
    │   └── admin/      # таблицы и формы админки
    ├── pages/          # HomePage, ArchivePage, QuestionPage, LoginPage, RegisterPage,
    │                   # ProfilePage, SuggestionsPage, NotFoundPage, admin/*
    └── utils/          # format.js, errors.js
```

Именованные экспорты. Страницы не вызывают Axios напрямую.

### 4.2. Состояние

- Серверные данные — локальный state + хук `useAsync` (loading / error / data). Глобальное состояние только для авторизации (`AuthContext`).
- `AuthContext`: `{ user, status: 'loading' | 'authenticated' | 'guest', login, register, logout }`.

### 4.3. Токены и Axios

- `tokenStore.js` — переменная модуля (в памяти): `get/set/clearAccessToken`. Никакого localStorage/sessionStorage.
- `client.js`: Axios с `baseURL: '/api'`, `withCredentials: true`; request-interceptor добавляет `Authorization`; response-interceptor при 401 (кроме `/auth/*`) вызывает единый refresh и повторяет запрос один раз.
- **Single-flight refresh (в пределах одной вкладки):** пока идёт refresh, все остальные запросы этой вкладки ждут один и тот же Promise (это же защищает от двойного вызова эффектов React StrictMode, который иначе мог бы трактоваться как повторное использование токена).
- **Несколько вкладок и политика `refreshFlow`:** у каждой вкладки свой JS-контекст, поэтому single-flight между вкладками не работает; параллельные обновления обрабатывает окно 10 секунд на backend (`TZ.md` §12). Политика ошибок живёт только в модуле `refreshFlow.js`:
  - `invalid_refresh_token` и `refresh_token_reused` — повтора нет, сессия завершается;
  - `refresh_race` — ровно один повтор через 1 секунду (cookie общая для вкладок и к этому моменту уже обновлена победившей вкладкой); если повтор тоже не удался (например, победитель ответил слишком медленно), сессия вкладки завершается;
  - любой другой результат (403, 429, сетевая ошибка) — повтора нет.
  HTTP-вызов и ожидание передаются в модуль параметрами, поэтому его проверяют тесты на встроенном `node:test` без браузера (`npm test`, без новых зависимостей).
- Восстановление сессии при загрузке: `AuthContext` вызывает `POST /auth/refresh`; 401 для гостя — штатная ситуация, ошибка не показывается.
- При окончательной неудаче refresh (для `refresh_race` — после единственного повтора; для `invalid_refresh_token` и `refresh_token_reused` — сразу): очистить токен в памяти, `status = 'guest'`, редирект на `/login?next=…` для защищённых страниц. Cookie клиент не стирает: её очищает только успешный logout.
- `ProtectedRoute` ждёт `status !== 'loading'`; `AdminRoute` дополнительно проверяет `user.role === 'admin'` (только удобство, реальная защита на backend).

### 4.3.1. Изоляция моков (Этап 2 → 10)

Компоненты и страницы импортируют только `src/api/*`. На Этапе 2 модули `src/api/*` возвращают данные из `src/mocks/*` (Promise с небольшой задержкой), форма данных **совпадает с `API.md`**. Этап, подключающий endpoint, переписывает соответствующий `*Api.js` на Axios и удаляет файлы моков, которые больше не нужны.

### 4.4. Маршруты

| Путь | Доступ | Подключение к API |
|---|---|---|
| `/` | все | Этап 5 (серия — Этап 7, оценка — Этап 8) |
| `/archive` | все | Этап 6 |
| `/questions/:slug` | все | Этап 5 (оценка — Этап 8) |
| `/login`, `/register` | гости | Этап 4 |
| `/profile` | user | Этап 7 (мои предложения — Этап 8) |
| `/suggestions` | user | Этап 8 |
| `/admin`, `/admin/questions`, `/admin/categories`, `/admin/suggestions`, `/admin/users`, `/admin/analytics` | admin | Этап 9 (на Этапе 2 — layout и пустые разделы) |
| `*` | все | NotFoundPage (Этап 2) |

### 4.5. Карта компонентов и этапов подключения

| Компонент | Создан | Подключён к API |
|---|---|---|
| Navbar, Footer, ui/* | 2 | Navbar учитывает авторизацию — 4 |
| LoginPage, RegisterPage, AuthContext, ProtectedRoute, AdminRoute | 4 | 4 |
| QuestionCard, OptionList, VoteButton, ResultsBars, GuestPrompt, ShareButton | 2 | 5 |
| StreakBadge | 2 | 7 (до этого не отображается) |
| FeedbackForm | 2 | 8 |
| ArchiveFilters, ArchiveCard, Pagination | 2 | 6 |
| ProfileHeader | 2 | 7 (данные из `/auth/me`) |
| StatsGrid, VoteHistory, AchievementsGrid | 2 | 7 |
| MySuggestions, SuggestionForm | 2 | 8 |
| Админ-таблицы, формы, карточки статистики | 9 | 9 |

### 4.6. Состояния интерфейса

Каждый экран с данными обрабатывает четыре состояния: loading, empty, error, success. Ошибки API показываются через `utils/errors.js` (код → русское сообщение) и Toast.

## 5. Соответствие документов

| Тема | Источник истины |
|---|---|
| Правила продукта и алгоритмы | `TZ.md` |
| Таблицы, ограничения | `DATABASE.md` |
| Endpoints, коды ошибок | `API.md` |
| Порядок работ, приёмка | `STAGES.md` |
