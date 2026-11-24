# Разработка — «Голос дня»

## 1. Требования

Docker и Docker Compose, Git. Для работы вне контейнеров (необязательно): актуальные Python 3.12+ и Node.js LTS.

## 2. Первый запуск

```bash
git clone <repo> voice-of-the-day && cd voice-of-the-day
cp .env.example .env          # при необходимости поправить значения
docker compose up --build
```

| Что | Адрес |
|---|---|
| Приложение | http://localhost:5173 |
| API напрямую | http://localhost:8000/api/health |
| Swagger UI | http://localhost:8000/api/docs |

Миграции применяются автоматически при старте backend.

## 3. Ежедневные команды

```bash
# dev/test: категории, достижения и примерные вопросы (повторяемо; в production отказывается работать)
docker compose exec backend python -m app.cli seed

# любое окружение: только справочник достижений (повторяемо, ничего не публикует)
docker compose exec backend python -m app.cli seed-reference

# демо-пользователи и голоса (доступно с Этапа 5, только не в production)
docker compose exec backend python -m app.cli seed-demo

# создать первого администратора (доступно с Этапа 4; пароль спросит интерактивно)
docker compose exec backend python -m app.cli create-admin --email you@example.com --username admin

# миграции
docker compose exec backend alembic upgrade head
docker compose exec backend alembic downgrade -1
docker compose exec backend alembic revision --autogenerate -m "описание"
docker compose exec backend alembic check

# тесты backend (на PostgreSQL, база voice_test)
docker compose exec backend pytest
docker compose exec backend pytest -x -q tests/db

# frontend
docker compose exec frontend npm run lint
docker compose exec frontend npm run build
docker compose exec frontend npm test      # с Этапа 4: тесты refreshFlow (node:test)

# сбросить БД полностью
docker compose down -v && docker compose up --build
```

## 4. Переменные окружения (`.env.example`)

| Переменная | Назначение | Пример для dev |
|---|---|---|
| `APP_ENV` | `development` / `production` (в production отключены Swagger, `seed` и `seed-demo`) | `development` |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | учётные данные PostgreSQL | `voice` / `voice` / `voice` |
| `DATABASE_URL` | подключение backend | `postgresql+psycopg://voice:voice@db:5432/voice` |
| `TEST_DATABASE_URL` | подключение тестов | `postgresql+psycopg://voice:voice@db:5432/voice_test` |
| `JWT_SECRET_KEY` | секрет подписи JWT (≥ 32 символов; в production обязателен уникальный) | сгенерировать |
| `JWT_ALGORITHM` | алгоритм | `HS256` |
| `ACCESS_TOKEN_TTL_MINUTES` | срок access | `15` |
| `REFRESH_TOKEN_TTL_DAYS` | срок refresh | `7` |
| `REFRESH_REUSE_GRACE_SECONDS` | окно гонок refresh | `10` |
| `COOKIE_SECURE` | флаг `Secure` для cookie | `false` (в dev по HTTP) |
| `ALLOWED_ORIGINS` | список допустимых `Origin` (обязателен для login/refresh/logout) и CORS | `http://localhost:5173,http://localhost:8000` (второй нужен для Swagger UI) |
| `RATE_LIMIT_ENABLED` | включить лимиты | `true` (в тестах `false`) |
| `DEMO_PASSWORD` | пароль демо-пользователей | только для dev |
| `VITE_PROXY_TARGET` | куда Vite проксирует `/api` | `http://backend:8000` |

Генерация секрета: `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
Файл `.env` не коммитится.

## 4.1. Типичные проблемы

| Симптом | Причина и решение |
|---|---|
| Порт 5173/8000/5432 занят | остановить другой процесс или изменить порт в `docker-compose.yml` |
| Backend падает при старте | БД ещё не готова или неверный `DATABASE_URL`; смотреть `docker compose logs backend` |
| `voice_test` не существует | volume создан до init-скрипта; `conftest.py` создаст базу сам, либо `docker compose down -v` |
| Пользователя «выкидывает» после перезагрузки страницы | refresh-cookie не отправляется: открывать приложение через `:5173` (прокси), проверить `ALLOWED_ORIGINS` и `COOKIE_SECURE=false` в dev |
| 403 `forbidden_origin` на login/refresh/logout | `Origin` отсутствует или не входит в `ALLOWED_ORIGINS`. Запросы из curl или HTTPX должны явно передавать `Origin` (например, `-H "Origin: http://localhost:5173"`) |
| Разлогинивает при двойном рендере в dev | refresh вызывается не через единый single-flight (см. `ARCHITECTURE.md` §4.3) |
| Две вкладки разлогинились одновременно | ошибочный ответ refresh содержит `Set-Cookie`; backend вернул `invalid_refresh_token` вместо `refresh_race` в окне 10 с; либо вкладка не повторила refresh один раз после `refresh_race` (см. `ARCHITECTURE.md` §4.3, `TZ.md` §12) |
| Лишние запросы `/auth/refresh` у гостя | повтор допустим только после `refresh_race` и ровно один раз; для `invalid_refresh_token` (нет cookie) повтора быть не должно — проверить `refreshFlow` |
| Тесты видят «чужие» данные | не откатывается транзакция/не очищена БД в фикстуре |
| 429 в тестах | не отключён `RATE_LIMIT_ENABLED` |
| `alembic check` показывает diff | модель изменена без миграции |

## 4.2. Production и данные

- `seed` и `seed-demo` в production запрещены: опубликованные вопросы создаёт администратор через панель.
- После миграций в production вручную выполняются `python -m app.cli seed-reference` (справочник достижений) и `python -m app.cli create-admin`.
- В production: `APP_ENV=production`, `COOKIE_SECURE=true`, уникальный `JWT_SECRET_KEY`, `ALLOWED_ORIGINS` только с реальным доменом.

## 5. Git workflow

- Ветка `main` всегда рабочая. Работа — в ветках `stage-N-короткое-имя` (например `stage-5-voting`).
- Один этап = одна ветка = один pull request (даже в одиночку: PR — это самопроверка и история).
- Коммиты маленькие и по смыслу, формат Conventional Commits: `feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`.
  Примеры: `feat(auth): add refresh token rotation`, `test(votes): cover duplicate vote constraint`.
- Коммит делает владелец проекта. Claude Code коммиты не создаёт, а предлагает сообщения.
- Деструктивные команды (`reset --hard`, `push --force`, `clean -fd`) не используются.
- После слияния этапа — тег `stage-N` (по желанию).
- В репозиторий не попадают: `.env`, дампы БД, `node_modules`, `__pycache__`, тома Docker.

## 6. Как работать с Claude Code

1. Убедиться, что предыдущий этап принят: тесты зелёные, критерии приёмки выполнены.
2. Создать ветку этапа.
3. Запустить Claude Code в корне репозитория и вставить универсальный промпт из `docs/STAGES.md`.
4. Проверить результат по критериям приёмки этапа; тесты запускать самому.
5. Прочитать объяснение Claude (учебный режим) и разобраться в непонятном до перехода дальше.
6. Закоммитить, смержить, перейти к следующему этапу.

Если Claude сообщает о противоречии в документах — сначала решение, затем правка документов, затем продолжение.

## 7. Соглашения по коду

- **Backend:** типы везде; SQLAlchemy 2.0 (`select()`, `Mapped`); без бизнес-логики в обработчиках; ошибки через `AppError`; время только через `clock`; никаких `print` — логирование без секретов.
- **Frontend:** функциональные компоненты, хуки, именованные экспорты; API только через `src/api/*`; стили Tailwind; все состояния loading/empty/error/success.
- **Язык:** идентификаторы, комментарии и сообщения коммитов — английский допустим любой, но единообразно в проекте (рекомендуется английский для кода); тексты интерфейса и сообщения ошибок для пользователей — русский.
- **Тесты:** имя описывает поведение (`test_second_vote_returns_409`); один сценарий — один тест; данные создаются фабриками/фикстурами.

## 8. Definition of Done для этапа

- Реализованы все пункты этапа из `docs/STAGES.md` и ничего сверх них.
- Приложение запускается через `docker compose up --build`.
- Тесты этапа и все предыдущие проходят (реально запущены).
- Frontend: `npm run build` и `npm run lint` без ошибок; с Этапа 4 — `npm test`.
- `API.md` / `DATABASE.md` соответствуют коду.
- Предложено сообщение коммита.
