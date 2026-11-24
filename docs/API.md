# API — «Голос дня» (контракт)

**Статус:** предварительный контракт. Endpoint считается реализованным только после этапа, указанного в столбце «Этап». После каждого этапа документ сверяется с `/api/openapi.json`. Контракт меняется только с согласия владельца.

## 1. Общие соглашения

- Базовый путь: `/api`. Swagger UI: `/api/docs`, схема: `/api/openapi.json` (в production отключены).
- JSON, `snake_case`. Даты — `YYYY-MM-DD`, время — ISO 8601 UTC (`2026-11-09T12:00:00Z`).
- Аутентификация: `Authorization: Bearer <access_token>`. Refresh-токен — HttpOnly cookie `refresh_token` (`Path=/api/auth`, `SameSite=Strict`).
- Обозначения доступа: **public** — без токена; **optional** — токен необязателен (ответ зависит от пользователя); **user** — нужен токен; **admin** — нужен токен роли `admin`.
- «Сегодня» — дата UTC.

### 1.1. Формат ошибок

```json
{ "error": { "code": "already_voted", "message": "Вы уже голосовали в этом вопросе", "details": null } }
```

Ошибки валидации (422):

```json
{ "error": { "code": "validation_error", "message": "Некорректные данные",
  "details": [ { "field": "options", "message": "Должно быть от 2 до 4 вариантов" } ] } }
```

### 1.2. Пагинация

Параметры: `page` (≥ 1, по умолчанию 1), `page_size` (1–50, по умолчанию 10). Ответ:

```json
{ "items": [], "total": 0, "page": 1, "page_size": 10, "total_pages": 0 }
```

### 1.3. Каталог кодов ошибок

| HTTP | code |
|---|---|
| 401 | `not_authenticated`, `invalid_token`, `token_expired`, `invalid_credentials`, `invalid_refresh_token`, `refresh_race`, `refresh_token_reused` |
| 403 | `admin_required`, `forbidden_origin`, `results_hidden`, `vote_required` |
| 404 | `question_not_found`, `no_question_today`, `feedback_not_found`, `suggestion_not_found`, `category_not_found`, `user_not_found` |
| 409 | `email_taken`, `username_taken`, `already_voted`, `voting_closed`, `feedback_exists`, `date_taken`, `slug_taken`, `invalid_status`, `question_locked`, `question_not_deletable`, `category_in_use`, `category_name_taken`, `category_slug_taken`, `cannot_change_own_role` |
| 422 | `validation_error`, `invalid_option`, `invalid_options_count`, `invalid_publish_date`, `invalid_date_range`, `category_not_found` (ссылка в теле), `reserved_slug` |
| 429 | `rate_limited` (+ заголовок `Retry-After`) |
| 500 | `internal_error` |
| 503 | `database_unavailable` (только `/health/ready`) |

### 1.4. Лимиты запросов

См. таблицу в `TZ.md` §12. Реализуются на Этапе 4.

### 1.5. Origin, cookie и кэширование (`/api/auth/*`)

- `POST /auth/login`, `/auth/refresh` и `/auth/logout` требуют заголовок `Origin` из списка `ALLOWED_ORIGINS` (login тоже устанавливает refresh-cookie). Отсутствующий или недопустимый `Origin` → 403 `forbidden_origin`, проверка выполняется до обработки учётных данных. `POST /auth/register` cookie не устанавливает и `Origin` не проверяет.
- Все ответы `/api/auth/*`, успешные и ошибочные, содержат `Cache-Control: no-store`.
- `Set-Cookie` присутствует только в успешных ответах login и refresh (установка) и logout (очистка). Ответы с ошибкой `Set-Cookie` не содержат и поэтому не могут изменить cookie, установленную успешным запросом из другой вкладки.

## 2. Общие схемы

**UserPublic** `{ "id": 1, "email": "a@b.com", "username": "alex", "role": "user", "created_at": "…Z" }`

**Category** `{ "id": 1, "name": "Еда и напитки", "slug": "food" }`

**Option** `{ "id": 31, "text": "Чай", "position": 1 }`

**Results**

```json
{
  "question_id": 12,
  "total_votes": 7,
  "options": [
    { "option_id": 31, "text": "Чай", "position": 1, "votes": 4, "percent": 57, "is_leader": true },
    { "option_id": 32, "text": "Кофе", "position": 2, "votes": 3, "percent": 43, "is_leader": false }
  ],
  "leader_option_ids": [31],
  "user_option_id": 32,
  "user_choice_is_leading": false
}
```

Правила: `percent` — целые, сумма 100 (при `total_votes = 0` все 0, лидеров нет). `user_option_id` и `user_choice_is_leading` — `null` для гостя и для пользователя, не голосовавшего.

**QuestionDetail**

```json
{
  "id": 12, "slug": "seed-2026-11-10", "title": "Чай или кофе утром?",
  "category": { "id": 2, "name": "Еда и напитки", "slug": "food" },
  "publish_date": "2026-11-10",
  "voting_state": "open",
  "options": [ { "id": 31, "text": "Чай", "position": 1 } ],
  "has_voted": false,
  "user_option_id": null,
  "results_visible": false,
  "results": null
}
```

`voting_state`: `open` (дата = сегодня) или `closed`. `results_visible` и `results` — по правилам `TZ.md` §8.

**Suggestion** (для автора)

```json
{ "id": 5, "title": "…", "category": { "id": 1, "name": "…", "slug": "…" },
  "options": [ { "position": 1, "text": "…" } ],
  "status": "pending", "moderation_note": null,
  "question_slug": null, "created_at": "…Z" }
```
`question_slug` заполнен только при статусе `published`.

## 3. Индекс endpoints

| # | Метод | Путь | Доступ | Этап |
|---|---|---|---|---|
| 1 | GET | `/api/health` | public | 1 |
| 2 | GET | `/api/health/ready` | public | 1 |
| 3 | POST | `/api/auth/register` | public | 4 |
| 4 | POST | `/api/auth/login` | public | 4 |
| 5 | POST | `/api/auth/refresh` | cookie | 4 |
| 6 | POST | `/api/auth/logout` | cookie | 4 |
| 7 | GET | `/api/auth/me` | user | 4 |
| 8 | GET | `/api/questions/today` | optional | 5 |
| 9 | GET | `/api/questions/{slug}` | optional | 5 |
| 10 | POST | `/api/questions/{question_id}/vote` | user | 5 |
| 11 | GET | `/api/questions/{question_id}/results` | optional | 5 |
| 12 | GET | `/api/questions` | optional | 6 |
| 13 | GET | `/api/categories` | public | 6 |
| 14 | GET | `/api/users/me/stats` | user | 7 |
| 15 | GET | `/api/users/me/votes` | user | 7 |
| 16 | GET | `/api/users/me/achievements` | user | 7 |
| 17 | POST | `/api/suggestions` | user | 8 |
| 18 | GET | `/api/suggestions/me` | user | 8 |
| 19 | POST | `/api/questions/{question_id}/feedback` | user | 8 |
| 20 | GET | `/api/questions/{question_id}/feedback/me` | user | 8 |
| 21 | GET | `/api/admin/questions` | admin | 9 |
| 22 | GET | `/api/admin/questions/{id}` | admin | 9 |
| 23 | POST | `/api/admin/questions` | admin | 9 |
| 24 | PUT | `/api/admin/questions/{id}` | admin | 9 |
| 25 | DELETE | `/api/admin/questions/{id}` | admin | 9 |
| 26 | POST | `/api/admin/questions/{id}/publish` | admin | 9 |
| 27 | POST | `/api/admin/questions/{id}/archive` | admin | 9 |
| 28 | GET | `/api/admin/questions/{id}/feedback` | admin | 9 |
| 29 | GET | `/api/admin/categories` | admin | 9 |
| 30 | POST | `/api/admin/categories` | admin | 9 |
| 31 | PUT | `/api/admin/categories/{id}` | admin | 9 |
| 32 | DELETE | `/api/admin/categories/{id}` | admin | 9 |
| 33 | GET | `/api/admin/suggestions` | admin | 9 |
| 34 | POST | `/api/admin/suggestions/{id}/approve` | admin | 9 |
| 35 | POST | `/api/admin/suggestions/{id}/reject` | admin | 9 |
| 36 | GET | `/api/admin/users` | admin | 9 |
| 37 | PATCH | `/api/admin/users/{id}/role` | admin | 9 |
| 38 | GET | `/api/admin/analytics` | admin | 9 |

Маршрут `/api/questions/today` объявляется раньше `/api/questions/{slug}`; slug `today` зарезервирован.

## 4. Health (Этап 1)

**GET /api/health** → 200 `{"status": "ok"}` (без обращения к БД).
**GET /api/health/ready** → 200 `{"status": "ok", "database": "ok"}` или 503 `{"status": "error", "database": "unavailable"}`. Используется healthcheck Compose.

## 5. Авторизация (Этап 4)

**POST /api/auth/register** — тело `{ "email", "username", "password" }` (подтверждение пароля проверяется на frontend). Лишние поля (в т.ч. `role`) → 422.
→ 201 `UserPublic`. Ошибки: 409 `email_taken`, 409 `username_taken`, 422, 429.

**POST /api/auth/login** — `{ "email", "password" }`
→ 200 `{ "access_token": "…", "token_type": "bearer", "expires_in": 900, "user": UserPublic }` + `Set-Cookie: refresh_token=…; HttpOnly; SameSite=Strict; Path=/api/auth`. Требует `Origin` (§1.5). Ошибки: 403 `forbidden_origin`, 401 `invalid_credentials` (одинаково для неверного email и пароля), 422, 429.

**POST /api/auth/refresh** — без тела, нужна cookie; обязательный `Origin` (§1.5).
→ 200 тот же формат, что у login; cookie заменяется (ротация атомарна). Ошибки (ни одна не содержит `Set-Cookie`):
- 401 `invalid_refresh_token` — cookie отсутствует, токен недействителен (подпись, тип, неизвестный) или просрочен. Frontend запрос не повторяет.
- 401 `refresh_race` — токен уже ротирован (отозван) не более 10 секунд назад, например другой вкладкой. Семья не отзывается, новый токен не выдаётся. Frontend повторяет refresh один раз через 1 секунду.
- 401 `refresh_token_reused` — отозванный токен предъявлен позже, чем через 10 секунд после отзыва; вся семья отозвана. Frontend запрос не повторяет.
- 403 `forbidden_origin`, 429.

Параллельные запросы с одной и той же cookie (в том числе из разных вкладок): ровно один получает 200 и новую cookie, остальные — 401 `refresh_race`.

**POST /api/auth/logout** — без тела; обязательный `Origin` (§1.5; без допустимого `Origin` → 403 `forbidden_origin`, даже если cookie нет); отзывает семью токена из cookie. → 204, cookie очищается (единственный ответ, очищающий cookie). Идемпотентен: без cookie при допустимом `Origin` тоже 204.

**GET /api/auth/me** → 200 `UserPublic`. Ошибки: 401 `not_authenticated` / `invalid_token` / `token_expired`.

## 6. Вопрос дня и голосование (Этап 5)

**GET /api/questions/today** (optional) → 200 `QuestionDetail`; 404 `no_question_today`.

**GET /api/questions/{slug}** (optional) → 200 `QuestionDetail`; 404 `question_not_found` (draft, archived, будущая дата и несуществующий slug неразличимы).

**POST /api/questions/{question_id}/vote** (user) — тело `{ "option_id": 31 }`
→ 201:

```json
{ "question_id": 12, "option_id": 31, "voted_at": "…Z",
  "results": Results,
  "new_achievements": [ { "code": "first_vote", "name": "…", "description": "…" } ] }
```
Поле `new_achievements` появляется на Этапе 7 (до этого отсутствует).
Ошибки: 401, 404 `question_not_found`, 409 `voting_closed` (дата вопроса раньше сегодня), 409 `already_voted`, 422 `invalid_option` (вариант не существует или чужой), 429.

**GET /api/questions/{question_id}/results** (optional) → 200 `Results`; 403 `results_hidden` (сегодняшний вопрос, пользователь не голосовал или гость); 404 `question_not_found`.

## 7. Архив и категории (Этап 6)

**GET /api/questions** (optional) — только завершённые `published`-вопросы (`publish_date` < сегодня), сортировка по дате по убыванию.
Параметры: `page`, `page_size`, `category` (slug), `date_from`, `date_to`.
Если `date_from` не задан — `сегодня − 60`; `date_to` ограничивается `сегодня − 1`. `date_from > date_to` → 422 `invalid_date_range`. Неизвестный `category` → пустой список.
→ 200 пагинация, элемент:

```json
{ "id": 12, "slug": "seed-2026-11-01", "title": "…", "category": Category,
  "publish_date": "2026-11-01", "total_votes": 7,
  "options": [ { "option_id": 31, "text": "Чай", "position": 1, "votes": 4, "percent": 57, "is_leader": true } ],
  "user_option_id": 32 }
```
Результаты рассчитываются той же функцией, что и `Results`.

**GET /api/categories** (public) → 200 `[ Category, … ]`, по имени.

## 8. Профиль (Этап 7)

**GET /api/users/me/stats** (user) → 200:

```json
{ "total_votes": 14, "current_streak": 3, "longest_streak": 5, "missed_questions": 2,
  "against_majority_count": 4, "against_majority_share": 0.29,
  "today_status": "pending", "member_since": "2026-10-01" }
```
`today_status`: `no_question` / `voted` / `pending`. Вопросы `archived` в статистике не учитываются. `against_majority_share` — `null`, если нет голосов за завершённые вопросы. Побочный эффект: ленивое начисление достижений.

**GET /api/users/me/votes** (user) — пагинация, по дате вопроса по убыванию. Элемент:

```json
{ "question_id": 12, "slug": "…", "title": "…", "category": Category, "publish_date": "2026-11-01",
  "option_id": 32, "option_text": "Кофе", "result": "against_majority" }
```
`result`: `pending` (вопрос сегодняшний), `with_majority`, `against_majority`.

**GET /api/users/me/achievements** (user) → 200 список всех достижений:

```json
[ { "code": "first_vote", "name": "Первый голос", "description": "…", "earned": true, "earned_at": "…Z" } ]
```
Побочный эффект: ленивое начисление.

## 9. Предложения и обратная связь (Этап 8)

**POST /api/suggestions** (user) — `{ "title", "category_id", "options": ["…", "…"] }` (title 10–200, options 2–4 строки по 1–100, без дублей без учёта регистра)
→ 201 `Suggestion`. Ошибки: 422 `validation_error`, 422 `category_not_found`, 429.

**GET /api/suggestions/me** (user) → 200 пагинация `Suggestion`, новые первыми.

**POST /api/questions/{question_id}/feedback** (user) — `{ "rating": 1-5, "is_clear": true, "comment": "необязательно ≤ 500" }`
→ 201 `{ "question_id", "rating", "is_clear", "comment", "created_at" }`. Ошибки: 403 `vote_required`, 404 `question_not_found`, 409 `feedback_exists`, 422, 429.

**GET /api/questions/{question_id}/feedback/me** (user) → 200 та же схема; 404 `feedback_not_found`.

## 10. Администрирование (Этап 9)

Все endpoints: 401 без токена, 403 `admin_required` для роли `user`.

**AdminQuestion**

```json
{ "id": 40, "slug": "q-a1b2c3d4", "title": "…", "status": "draft", "publish_date": null,
  "category": Category, "options": [ Option ], "votes_count": 0, "suggestion_id": null,
  "results": Results, "created_at": "…Z", "updated_at": "…Z", "published_at": null, "archived_at": null }
```
В админском `results` результаты видны всегда (пользовательские поля `null`).

**GET /api/admin/questions** — параметры `page`, `page_size`, `status`, `category_id`, `date_from`, `date_to` → пагинация (элементы без `results`).
**GET /api/admin/questions/{id}** → `AdminQuestion`; 404.
**POST /api/admin/questions** — `{ "title", "category_id", "options": [2–4 строки], "publish_date"?: "YYYY-MM-DD", "slug"?: "…" }` → 201 `AdminQuestion` (статус `draft`). Число вариантов 2–4: максимум гарантирует и БД, минимум проверяет сервис; нарушение → 422 `validation_error`. Ошибки: 409 `slug_taken`, 422 `reserved_slug`, 422 `category_not_found`, 422.
**PUT /api/admin/questions/{id}** — те же поля (полная замена) → 200. Ошибки: 409 `question_locked` (статус `archived` или есть голоса), 409 `slug_taken` (смена slug запрещена после публикации → 409 `question_locked`), 404, 422.
**DELETE /api/admin/questions/{id}** → 204 только для `draft`; иначе 409 `question_not_deletable`. Если вопрос создан из предложения — предложение возвращается в `pending`.
**POST /api/admin/questions/{id}/publish** — тело необязательно `{ "publish_date"?: "…" }` → 200 `AdminQuestion`. Ошибки: 409 `invalid_status` (не `draft`), 422 `invalid_publish_date` (нет даты или дата в прошлом), 409 `date_taken` (на дату уже есть другой `published`-вопрос; `archived` дату не занимают), 422 `invalid_options_count` (меньше 2 вариантов). Если есть связанное предложение — оно становится `published`.
**POST /api/admin/questions/{id}/archive** → 200; 409 `invalid_status` (не `published`). Дата вопроса освобождается: на неё можно сразу опубликовать другой вопрос. Вопрос и голоса остаются в БД, но исключаются из пользовательской статистики, серий и расчёта большинства; slug остаётся занятым.
**GET /api/admin/questions/{id}/feedback** → 200:

```json
{ "summary": { "count": 12, "average_rating": 4.2, "positive_share": 0.75, "unclear_share": 0.08 },
  "items": [ { "username": "alex", "rating": 5, "is_clear": true, "comment": "…", "created_at": "…Z" } ],
  "total": 12, "page": 1, "page_size": 10, "total_pages": 2 }
```
Параметры `page`, `page_size`. При 0 оценок: `count = 0`, остальные поля сводки `null`.

**Категории**
- **GET /api/admin/categories** → `[ { "id", "name", "slug", "questions_count" } ]`.
- **POST /api/admin/categories** — `{ "name", "slug" }` → 201. 409 `category_name_taken` / `category_slug_taken`.
- **PUT /api/admin/categories/{id}** — `{ "name", "slug" }` → 200; 404; 409 при дубле.
- **DELETE /api/admin/categories/{id}** → 204; 409 `category_in_use` (есть вопросы или предложения); 404.

**Предложения**
- **GET /api/admin/suggestions** — `status`, `page`, `page_size` → пагинация; элемент как `Suggestion` + `user: { id, username }`, `moderated_at`, `question_id`.
- **POST /api/admin/suggestions/{id}/approve** — `{ "note"?: "…" }` → 200 (предложение со статусом `approved` и `question_id` созданного черновика). 409 `invalid_status` (не `pending`), 404.
- **POST /api/admin/suggestions/{id}/reject** — `{ "note": "3–500 символов" }` → 200; 409 `invalid_status`; 422 без `note`; 404.

**Пользователи**
- **GET /api/admin/users** — `page`, `page_size`, `role`, `q` (поиск по email/username) → пагинация `{ id, email, username, role, created_at, votes_count }`.
- **PATCH /api/admin/users/{id}/role** — `{ "role": "user" | "admin" }` → 200 пользователь; 409 `cannot_change_own_role`; 404 `user_not_found`; 422.

**GET /api/admin/analytics** → 200:

```json
{
  "totals": { "users": 120, "votes": 3400, "questions_by_status": { "draft": 3, "published": 70, "archived": 1 },
              "suggestions_by_status": { "pending": 4, "approved": 1, "rejected": 2, "published": 3 },
              "feedback_count": 210, "average_rating": 4.1 },
  "activity_last_30_days": [ { "date": "2026-11-09", "voters": 40, "votes": 40 } ],
  "popular_categories": [ { "category_id": 2, "name": "Еда и напитки", "votes": 800 } ]
}
```
`activity_last_30_days` содержит запись для каждого из 30 последних дней (нули для пустых). `popular_categories` — топ-5 по числу голосов. Административные агрегаты считаются по всем данным, **включая `archived`**: `questions_by_status` всегда содержит ключ `archived` (0, если таких вопросов нет), а `votes`, активность, популярные категории и оценки включают данные архивных вопросов. Исключение `archived` из пользовательской статистики на эти счётчики не влияет.
