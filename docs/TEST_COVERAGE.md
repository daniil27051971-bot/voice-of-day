# Асинхронные API-тесты и покрытие кода

В проекте используется `pytest` для тестов, `pytest-asyncio` для `async`-тестов,
`httpx.AsyncClient` для асинхронных запросов к ASGI-приложению и `pytest-cov`
для измерения покрытия.

## 1. Установка Ubuntu command line в Windows

Откройте PowerShell от имени администратора и выполните:

```powershell
wsl --install -d Ubuntu
```

Перезагрузите компьютер, откройте Ubuntu из меню «Пуск» и создайте пользователя.
В терминале Ubuntu установите инструменты:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git
```

Перейдите в папку проекта Windows (пример для рабочего стола):

```bash
cd /mnt/c/Users/danii/Desktop/voice-of-day
```

## 2. Установка зависимостей

Для запуска тестов вместе с PostgreSQL удобнее использовать Docker Compose проекта:

```bash
docker compose up -d --build db backend
```

Зависимости тестирования (`pytest-asyncio` и `pytest-cov`) уже перечислены в
`backend/requirements-dev.txt` и устанавливаются образом backend.

Если backend запускается непосредственно в Ubuntu, создайте виртуальное окружение:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Для локального запуска также требуется доступная PostgreSQL и переменная
`TEST_DATABASE_URL`, указывающая на тестовую базу `voice_test`.

## 3. Запуск API-тестов

Все API-тесты:

```bash
docker compose exec backend pytest -q tests/api
```

Новые асинхронные тесты:

```bash
docker compose exec backend pytest -q tests/api/test_async_api.py
```

Асинхронные тесты используют `async def`, `await`, `asyncio.gather` и
`httpx.AsyncClient` с `ASGITransport`. Это позволяет выполнять несколько HTTP
запросов конкурентно в рамках event loop. Само приложение использует
синхронный SQLAlchemy; тесты не маскируют это под асинхронный драйвер БД.

## 4. Запуск покрытия

Текстовый отчёт с пропущенными строками и branch coverage:

```bash
docker compose exec backend pytest --cov=app --cov-branch --cov-report=term-missing
```

HTML-отчёт:

```bash
docker compose exec backend pytest --cov=app --cov-branch --cov-report=html
```

Отчёт будет доступен внутри контейнера по пути `/app/htmlcov/index.html`.
Чтобы скопировать его в текущую папку проекта:

```bash
docker compose cp backend:/app/htmlcov ./backend/htmlcov
```

## 5. Анализ результатов

- `TOTAL` — общий процент покрытия исходного кода приложения.
- `Missing` — номера строк, которые тесты не выполнили; их следует проверить и
  дополнить сценариями, если это значимая логика.
- `Branch` — процент проверенных ветвей условий (`if/else`, обработка ошибок).
  Branch coverage помогает обнаружить случаи, когда проверена только одна
  сторона условия.
- Высокий процент покрытия сам по себе не доказывает корректность: важны
  проверки ожидаемого HTTP-статуса, тела ответа, ошибок авторизации,
  валидации и граничных сценариев.

Для учебной работы рекомендуется приложить текстовый отчёт или папку `htmlcov`
и кратко отметить модули с наименьшим покрытием и какие дополнительные тесты
могут закрыть пропущенные ветви.

## 6. Последний подтверждённый результат — 03.12.2026

Полный запуск backend-тестов с измерением покрытия выполнен на локальной
тестовой базе PostgreSQL `voice_test`.

Команда запуска:

```powershell
$env:TEST_DATABASE_URL="postgresql+psycopg://postgres:postgres@127.0.0.1:5432/voice_test"
$env:APP_ENV="test"
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-branch --cov-report=term-missing -vv -x -o faulthandler_timeout=20
```

Результат последнего запуска:

- **200 passed** — все 200 тестов пройдены.
- Ошибок: **0**.
- Время выполнения: **94,42 секунды**.
- Общее покрытие кода: **93%**.
- Всего операторов: 1973, не покрыто: 97.
- Ветвлений: 324; покрыто: 277; частично: 47.
- Покрытие ветвлений: приблизительно **85,5%**.

Асинхронные API-тесты и тесты конфигурации безопасности также успешно пройдены.

Получено одно предупреждение о deprecated-интеграции Starlette с `httpx`. Оно не повлияло на прохождение тестов.
