# CLAUDE.md — Voice of the Day

## Project Overview

Voice of the Day is an educational full-stack web application for a developer portfolio. One question per day, one vote per user, results, archive, streaks, achievements, user suggestions, feedback, and an admin panel.

## Source of Truth

Read before any implementation decision:

1. `docs/TZ.md` — product rules and algorithms (highest priority)
2. `docs/DATABASE.md` — schema and constraints
3. `docs/API.md` — endpoint contract
4. `docs/ARCHITECTURE.md` — structure and patterns
5. `docs/STAGES.md` — the ten stages and acceptance criteria
6. `docs/DEVELOPMENT.md` — commands and workflow

If documents contradict each other or the request, **stop and report it with a proposed resolution** before writing code. Never silently change `API.md` or `DATABASE.md`; propose the change and wait for approval.

## Fixed Tech Stack

- Frontend: React, JavaScript (no TypeScript), Vite, React Router, Tailwind CSS, Axios, Context API (auth only).
- Backend: Python, FastAPI, SQLAlchemy 2.0 **sync** (`Session`), psycopg 3, Alembic, Pydantic v2 + pydantic-settings, **PyJWT**, **pwdlib + Argon2**, slowapi, Pytest, HTTPX.
- Infrastructure: PostgreSQL, Docker, Docker Compose (db + backend + frontend), Git.

Do not add dependencies or technologies (Redux, React Query, Celery, Redis, cron, APScheduler, async SQLAlchemy, SQLite) without justification and owner approval.

## Owner Decisions (do not revisit)

- Access token lives only in frontend memory; refresh token only in an HttpOnly cookie.
- Questions have 2–4 options everywhere. Statuses: `draft`, `published`, `archived`.
- App time zone is UTC. "Today" comes only from `core/clock.py` / the `get_today` dependency.
- Today's question results are hidden until the user votes; results of closed questions are public.
- Visibility and voting windows are derived from `status` + `publish_date`. No background jobs.
- Published questions with votes can't be edited or physically deleted. Only drafts can be deleted. Categories in use can't be deleted.
- Approving a suggestion creates a draft question; publishing it marks the suggestion `published`.
- The first admin is created by the CLI command `python -m app.cli create-admin`.
- Rate limiting is implemented in Stage 4; seed data in Stage 3.
- DB constraints are tested on real PostgreSQL, never SQLite.
- Option count: the DB guarantees at most 4 (`position BETWEEN 1 AND 4` + unique `(question_id, position)`); the service guarantees at least 2 on creation and on publication.
- Refresh errors are split: `invalid_refresh_token` (missing/invalid/expired; no retry), `refresh_race` (token rotated ≤ 10 s ago, e.g. by another tab; the frontend retries refresh exactly once after 1 s), `refresh_token_reused` (revoked token reused outside the window; whole family revoked; no retry). Single-flight is per tab only; cross-tab races are handled by the backend 10-second window (no family revocation, no second token). Rotation is atomic. Error responses never set or clear cookies.
- `Origin` is mandatory and checked for login, refresh, and logout (missing/invalid → 403 `forbidden_origin`). All `/api/auth/*` responses carry `Cache-Control: no-store`.
- Archiving frees the question's date. Archived questions stay in the DB but are excluded from user stats, streaks, and majority; admin analytics still count them (including by status).
- `seed` is dev/test only and refuses to run in production; production questions are created by the admin via the panel. `seed-reference` (achievements only) is production-safe.

## General Rules

1. Implement only the requested stage. Never continue to the next stage on your own.
2. Inspect the repository before editing. Preserve working functionality.
3. Don't rewrite existing modules without a clear reason.
4. Don't use mock data in completed features. Mocks exist only in `frontend/src/mocks/` during Stage 2 and are removed as each API is connected.
5. No unfinished TODOs in completed functionality.
6. Prefer readable, explicit code over clever abstractions.
7. Don't implement anything outside `docs/TZ.md`.

## Educational Mode

The owner is learning full-stack development. For every stage, **explain in Russian**: the purpose of the functionality, key architectural decisions, the role of new files, how the main functions work, commands to run and verify, and common errors with their causes. Code identifiers and comments are in English; user-facing UI text is in Russian.

## Backend Rules

- Layers: `api/` (HTTP only), `schemas/`, `models/`, `services/` (business logic), `db/`, `core/`.
- Route handlers parse input, call a service, return a response. No business rules or raw SQL in handlers.
- Services take a `Session` and explicit arguments (including `today`); they never call `datetime.now()` directly.
- Raise `AppError(code, message, status)`; the error format is defined in `API.md` §1.1.
- Use SQLAlchemy 2.0 syntax. Schema changes only through Alembic migrations; `alembic check` must be clean.
- Pydantic schemas use `extra="forbid"`.
- Percentages, leaders, streaks, and achievements are computed only by the functions specified in `docs/TZ.md` §8–9; reuse them, don't reimplement.

## Frontend Rules

- Functional components, hooks, named exports.
- API calls only in `src/api/*`; pages and components never call Axios directly.
- The access token is kept in `tokenStore.js` (module memory). Never use localStorage/sessionStorage for tokens.
- Token refresh goes through `src/api/refreshFlow.js`: single-flight per tab, one retry only after `refresh_race` (see `docs/ARCHITECTURE.md` §4.3).
- Every data screen handles loading, empty, error, and success states.
- Tailwind for styling; respect `prefers-reduced-motion`.
- Authorization checks on the frontend are UX only; the backend is the authority.

## Security Rules

- Never store or log plain-text passwords, access tokens, or refresh tokens. Never return password hashes.
- Validate all input; enforce length limits; check ownership of resources.
- Protect admin endpoints with `require_admin`; never trust frontend checks.
- Prevent duplicate votes and cross-question options at the database level (unique constraint + composite FK).
- Never commit `.env` or secrets.
- Refresh tokens: hashed in DB, atomically rotated on use, reuse detection by `family_id`, 10-second grace window, mandatory `Origin` check on login/refresh/logout, `Cache-Control: no-store` on `/api/auth/*`, error responses never touch cookies.

## Testing Rules

- Every stage ships tests for: success, validation errors, authorization failures, important edge cases.
- Database-constraint and migration tests run on real PostgreSQL (`TEST_DATABASE_URL`).
- Control time through `get_today` and `now_utc` overrides (clock module); never sleep or depend on the real date.
- Run tests inside Docker: `docker compose exec backend pytest`. Frontend: `npm run build`, `npm run lint`, and (from Stage 4) `npm test` — Node's built-in `node:test` for the refresh flow only; no new dependencies.
- **Never claim tests passed unless you actually ran them.** If something can't be run, say why.

## Git Rules

- Don't run destructive Git commands (`reset --hard`, `push --force`, `clean -fd`).
- Don't delete or overwrite the owner's work.
- Don't create commits unless explicitly asked; suggest a Conventional Commits message after each stage.

## Workflow for Every Stage

1. Read the documents and the stage section in `docs/STAGES.md`.
2. Inspect the repository; identify what already exists.
3. Report any contradictions; wait for resolution if blocking.
4. Write a short implementation plan.
5. Implement only the stage scope.
6. Run the relevant tests and checks; fix failures.
7. Verify `API.md` / `DATABASE.md` against the real code; report any needed contract changes instead of silently editing.
8. Summarize changed files, test results (actually executed), and how to verify.
9. Explain the work (Educational Mode).
10. Stop and wait for the owner.

## Definition of Done

A stage is complete only when: all its items and acceptance criteria in `docs/STAGES.md` are met; the app still starts via `docker compose up --build`; relevant and previous tests pass; documentation matches the code; nothing unrelated is broken.
