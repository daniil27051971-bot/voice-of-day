# База данных — «Голос дня»

СУБД: PostgreSQL. ORM: SQLAlchemy 2.0 (sync). Миграции: Alembic. Все метки времени — `timestamptz` (UTC).
Реализуется на Этапе 3 (миграция `0002`; миграция `0001` — пустая baseline из Этапа 1).
Фактическая схема после реализации обязана совпадать с этим документом (`alembic check` без diff).

## 1. Соглашения

- Первичные ключи — `integer` identity, имя `id`.
- Перечисления (`role`, `status`) — `varchar` + `CHECK` (не native ENUM: проще миграции).
- Имена ограничений задаются `naming_convention` в `MetaData` (`pk_`, `fk_`, `uq_`, `ix_`, `ck_`).
- `created_at` — `server_default now()`; `updated_at` обновляется при изменении.
- Что гарантирует БД, а что сервис — см. раздел 5.

## 2. ER-диаграмма

```mermaid
erDiagram
    users ||--o{ refresh_tokens : "has"
    users ||--o{ votes : "casts"
    users ||--o{ suggestions : "submits"
    users ||--o{ feedback : "leaves"
    users ||--o{ user_achievements : "earns"
    categories ||--o{ questions : "groups"
    categories ||--o{ suggestions : "classifies"
    questions ||--|{ options : "has"
    questions ||--o{ votes : "receives"
    options ||--o{ votes : "chosen in"
    votes ||--o| feedback : "enables"
    suggestions ||--|{ suggestion_options : "has"
    suggestions |o--o| questions : "becomes draft of"
    achievements ||--o{ user_achievements : "granted as"

    users {
        int id PK
        varchar email UK
        varchar username
        varchar password_hash
        varchar role
        timestamptz created_at
        timestamptz updated_at
    }
    refresh_tokens {
        int id PK
        int user_id FK
        uuid family_id
        char token_hash UK
        timestamptz expires_at
        timestamptz revoked_at
        timestamptz created_at
    }
    categories {
        int id PK
        varchar name UK
        varchar slug UK
        timestamptz created_at
    }
    questions {
        int id PK
        int category_id FK
        varchar title
        varchar slug UK
        varchar status
        date publish_date
        int created_by FK
        timestamptz published_at
        timestamptz archived_at
        timestamptz created_at
        timestamptz updated_at
    }
    options {
        int id PK
        int question_id FK
        varchar text
        smallint position
    }
    votes {
        int id PK
        int user_id FK
        int question_id FK
        int option_id FK
        timestamptz created_at
    }
    suggestions {
        int id PK
        int user_id FK
        int category_id FK
        int question_id FK
        varchar title
        varchar status
        varchar moderation_note
        int moderated_by FK
        timestamptz moderated_at
        timestamptz created_at
        timestamptz updated_at
    }
    suggestion_options {
        int id PK
        int suggestion_id FK
        varchar text
        smallint position
    }
    feedback {
        int id PK
        int user_id FK
        int question_id FK
        smallint rating
        boolean is_clear
        varchar comment
        timestamptz created_at
    }
    achievements {
        int id PK
        varchar code UK
        varchar name
        varchar description
    }
    user_achievements {
        int id PK
        int user_id FK
        int achievement_id FK
        timestamptz earned_at
    }
```

## 3. Таблицы

### users

| Поле | Тип | NULL | Ограничения |
|---|---|---|---|
| id | integer | нет | PK |
| email | varchar(254) | нет | UNIQUE `uq_users_email`; CHECK `email = lower(email)` |
| username | varchar(30) | нет | CHECK длина 3–30; UNIQUE индекс по `lower(username)` `uq_users_username_lower` |
| password_hash | varchar(255) | нет | Argon2-хеш |
| role | varchar(16) | нет | default `'user'`; CHECK `role IN ('user','admin')` |
| created_at, updated_at | timestamptz | нет | default `now()` |

### refresh_tokens

| Поле | Тип | NULL | Ограничения |
|---|---|---|---|
| id | integer | нет | PK |
| user_id | integer | нет | FK → users(id) ON DELETE CASCADE; индекс |
| family_id | uuid | нет | индекс; одна «семья» на цепочку ротаций |
| token_hash | char(64) | нет | UNIQUE `uq_refresh_tokens_token_hash` (SHA-256 hex) |
| expires_at | timestamptz | нет | |
| revoked_at | timestamptz | да | NULL = действует |
| created_at | timestamptz | нет | default `now()` |

Ротация токена атомарна: токен отзывается условным обновлением «только если `revoked_at IS NULL`» с проверкой числа затронутых строк. Запрос, предъявивший уже отозванный токен, обрабатывается так: если `revoked_at` не старше 10 секунд (время — из `core/clock`) — 401 `refresh_race` без отзыва семьи и без нового токена; позже — 401 `refresh_token_reused` и отзыв семьи. Отсутствующая, недействительная, неизвестная или просроченная cookie — 401 `invalid_refresh_token`.

### categories

| Поле | Тип | NULL | Ограничения |
|---|---|---|---|
| id | integer | нет | PK |
| name | varchar(50) | нет | UNIQUE |
| slug | varchar(60) | нет | UNIQUE `uq_categories_slug` |
| created_at | timestamptz | нет | default `now()` |

### questions

| Поле | Тип | NULL | Ограничения |
|---|---|---|---|
| id | integer | нет | PK |
| category_id | integer | нет | FK → categories(id) **ON DELETE RESTRICT**; индекс |
| title | varchar(200) | нет | CHECK длина 10–200 |
| slug | varchar(80) | нет | UNIQUE `uq_questions_slug` |
| status | varchar(16) | нет | default `'draft'`; CHECK `IN ('draft','published','archived')` |
| publish_date | date | да | CHECK `status <> 'published' OR publish_date IS NOT NULL` |
| created_by | integer | да | FK → users(id) ON DELETE SET NULL (NULL для seed) |
| published_at, archived_at | timestamptz | да | ставятся сервисом при переходах |
| created_at, updated_at | timestamptz | нет | |

Индексы: **частичный UNIQUE** `uq_questions_published_date` на `(publish_date) WHERE status = 'published'` (не больше одного опубликованного вопроса в день); `ix_questions_status_publish_date (status, publish_date)`.

Индекс действует только для статуса `published`: после архивации вопроса его дата **освобождается** (`publish_date` у архивной записи сохраняется, но дату не занимает), и на неё можно опубликовать другой вопрос. Slug архивного вопроса остаётся занятым (`uq_questions_slug`). Архивные вопросы, их варианты и голоса остаются в БД.

### options

| Поле | Тип | NULL | Ограничения |
|---|---|---|---|
| id | integer | нет | PK |
| question_id | integer | нет | FK → questions(id) ON DELETE CASCADE |
| text | varchar(100) | нет | CHECK `char_length(btrim(text)) >= 1` |
| position | smallint | нет | CHECK `position BETWEEN 1 AND 4` |

Ограничения:
- `uq_options_question_position` UNIQUE `(question_id, position)` — порядок показа и **потолок в 4 варианта**.
- `uq_options_id_question` UNIQUE `(id, question_id)` — цель составного внешнего ключа из `votes`.
- `uq_options_question_text_lower` UNIQUE `(question_id, lower(text))` — без дублей.

**Число вариантов.** БД гарантирует **максимум 4** варианта: `position BETWEEN 1 AND 4` плюс уникальность `(question_id, position)`. **Минимум 2** БД не проверяет: это делает сервис при создании вопроса (и изменении черновика) и при публикации. Для `suggestion_options` так же: максимум — БД, минимум — сервис при создании предложения.

### votes

| Поле | Тип | NULL | Ограничения |
|---|---|---|---|
| id | integer | нет | PK |
| user_id | integer | нет | FK → users(id) ON DELETE RESTRICT |
| question_id | integer | нет | FK → questions(id) ON DELETE RESTRICT |
| option_id | integer | нет | см. составной FK |
| created_at | timestamptz | нет | default `now()` |

Ограничения:
- `uq_votes_user_question` UNIQUE `(user_id, question_id)` — **защита от повторного голоса**.
- `fk_votes_option_question` **составной FK** `(option_id, question_id) → options(id, question_id)` ON DELETE RESTRICT — **вариант принадлежит именно этому вопросу**.
- Индексы: `ix_votes_question_option (question_id, option_id)` (агрегаты результатов), `ix_votes_created_at` (аналитика активности).

### suggestions

| Поле | Тип | NULL | Ограничения |
|---|---|---|---|
| id | integer | нет | PK |
| user_id | integer | нет | FK → users(id) ON DELETE RESTRICT; индекс |
| category_id | integer | нет | FK → categories(id) ON DELETE RESTRICT |
| question_id | integer | да | FK → questions(id) ON DELETE SET NULL; UNIQUE `uq_suggestions_question_id` |
| title | varchar(200) | нет | CHECK длина 10–200 |
| status | varchar(16) | нет | default `'pending'`; CHECK `IN ('pending','approved','rejected','published')` |
| moderation_note | varchar(500) | да | |
| moderated_by | integer | да | FK → users(id) ON DELETE SET NULL |
| moderated_at | timestamptz | да | |
| created_at, updated_at | timestamptz | нет | |

Индекс `ix_suggestions_status_created_at (status, created_at)`.

### suggestion_options

| Поле | Тип | NULL | Ограничения |
|---|---|---|---|
| id | integer | нет | PK |
| suggestion_id | integer | нет | FK → suggestions(id) ON DELETE CASCADE |
| text | varchar(100) | нет | CHECK `char_length(btrim(text)) >= 1` |
| position | smallint | нет | CHECK 1–4; UNIQUE `(suggestion_id, position)` |

### feedback

| Поле | Тип | NULL | Ограничения |
|---|---|---|---|
| id | integer | нет | PK |
| user_id | integer | нет | |
| question_id | integer | нет | FK → questions(id) ON DELETE RESTRICT; индекс |
| rating | smallint | нет | CHECK `BETWEEN 1 AND 5` |
| is_clear | boolean | нет | |
| comment | varchar(500) | да | |
| created_at | timestamptz | нет | default `now()` |

Ограничения:
- `uq_feedback_user_question` UNIQUE `(user_id, question_id)` — одна оценка.
- `fk_feedback_vote` **составной FK** `(user_id, question_id) → votes(user_id, question_id)` ON DELETE RESTRICT — оценить можно только после голоса (целью служит `uq_votes_user_question`).

### achievements

| Поле | Тип | NULL | Ограничения |
|---|---|---|---|
| id | integer | нет | PK |
| code | varchar(50) | нет | UNIQUE `uq_achievements_code` |
| name | varchar(100) | нет | |
| description | varchar(255) | нет | |

### user_achievements

| Поле | Тип | NULL | Ограничения |
|---|---|---|---|
| id | integer | нет | PK |
| user_id | integer | нет | FK → users(id) ON DELETE CASCADE |
| achievement_id | integer | нет | FK → achievements(id) ON DELETE RESTRICT |
| earned_at | timestamptz | нет | default `now()` |

UNIQUE `uq_user_achievements_user_achievement (user_id, achievement_id)` — достижение не выдаётся дважды.

## 4. Политика удаления (ON DELETE)

| Связь | Действие | Причина |
|---|---|---|
| questions → options | CASCADE | варианты принадлежат вопросу; удаляется только черновик |
| votes → questions / options / users | RESTRICT | голоса нельзя потерять ни при каком удалении |
| feedback → questions / votes | RESTRICT | оценка не живёт без голоса и вопроса |
| questions → categories | RESTRICT | категорию с вопросами удалять нельзя |
| suggestions → categories / users | RESTRICT | |
| suggestions → questions | SET NULL | при удалении черновика предложение возвращается в `pending` (сервис) |
| suggestion_options → suggestions | CASCADE | |
| refresh_tokens, user_achievements → users | CASCADE | производные данные |

Удаление пользователей в MVP не поддерживается.

## 5. Кто что гарантирует

| Инвариант | БД | Сервис |
|---|---|---|
| Один голос на вопрос | `uq_votes_user_question` | ловит `IntegrityError` → 409 |
| Вариант принадлежит вопросу | составной FK | предварительная проверка → 422 `invalid_option` |
| Не более 4 вариантов | `position BETWEEN 1 AND 4` + UNIQUE `(question_id, position)` | схемы Pydantic (дополнительно) |
| Не менее 2 вариантов | — (БД не проверяет) | сервис: создание вопроса, изменение черновика, публикация; для предложений — создание |
| Один published-вопрос в день | частичный UNIQUE (только `published`; после `archived` дата свободна) | проверка → 409 `date_taken` |
| Published имеет дату | CHECK | |
| Окно голосования (дата = сегодня) | — | `vote_service` |
| Оценка только после голоса | составной FK | проверка → 403 `vote_required` |
| Одна оценка | UNIQUE | → 409 `feedback_exists` |
| Достижение один раз | UNIQUE | `ON CONFLICT DO NOTHING` |
| Refresh-токен ротируется один раз | — | условный отзыв (`revoked_at IS NULL`); проигравший параллельный запрос → 401 `refresh_race` (окно 10 с) |
| Нельзя удалить вопрос с голосами | RESTRICT | только черновики → 409 `question_not_deletable` |
| Нельзя редактировать опубликованный вопрос с голосами | — | → 409 `question_locked` |
| Категория без вопросов при удалении | RESTRICT | → 409 `category_in_use` |
| Email/username без учёта регистра | CHECK + UNIQUE по `lower()` | нормализация |

## 6. Seed-данные (Этап 3)

Команды повторяемы (upsert по естественным ключам, без дублей и без падения при повторном запуске):

| Команда | Что делает | Окружение |
|---|---|---|
| `python -m app.cli seed` | категории, достижения и 62 примерных вопроса (ниже) | **только dev/test**. При `APP_ENV=production` отказывается выполняться (код возврата ≠ 0) и ничего не создаёт |
| `python -m app.cli seed-reference` | только справочник достижений (6 записей); ничего не публикует | любое, включая production |

Обычный `seed` не должен автоматически наполнять production опубликованными вопросами. В production категории и вопросы создаёт администратор через панель (Этап 9).

- **Категории (6):** `everyday` Повседневность, `food` Еда и напитки, `tech` Технологии, `travel` Путешествия, `fun` Развлечения, `work-life` Работа и учёба.
- **Достижения (6):** `first_vote`, `streak_7`, `streak_30`, `votes_100`, `against_majority_10`, `suggestions_5` (названия и описания на русском).
- **Вопросы:** 62 штуки с датами от `сегодня − 59` до `сегодня + 2` (59 завершённых, 1 сегодняшний, 2 запланированных). Статус `published`, slug `seed-YYYY-MM-DD`, 2–4 варианта, нейтральные нестрогие темы без политики. Если на дату уже есть `published`-вопрос (не seed), дата пропускается.

Демо-голоса и демо-пользователи (`seed-demo`) добавляются на Этапе 5 (требуют хеширования паролей из Этапа 4), в production-режиме запрещены.

## 7. Тестирование БД

- Тесты ограничений выполняются на **настоящей PostgreSQL** (`TEST_DATABASE_URL`, база `voice_test`), схема создаётся командой `alembic upgrade head` (так проверяются и миграции).
- Обязательные проверки (Этап 3): дубль голоса; голос за вариант другого вопроса; потолок в 4 варианта; два `published` на одну дату; освобождение даты после `archived`; удаление вопроса с голосами запрещено; каскадное удаление черновика; оценка без голоса запрещена; дубль достижения; дубль slug/code/token_hash; регистронезависимые email/username; CHECK на `role`, `status`, `rating`, `position`.
- `alembic upgrade head` и `alembic downgrade base` работают на пустой базе.
- Варианты: БД принимает позиции 1–4 и отвергает позицию 5 и дубль позиции; отсутствие минимума в 2 варианта на уровне БД — ожидаемо (проверка сервисом, Этапы 8–9).
- Seed: `seed` повторяем; при `APP_ENV=production` ничего не создаёт и завершается ошибкой; `seed-reference` создаёт ровно 6 достижений и повторяем.
