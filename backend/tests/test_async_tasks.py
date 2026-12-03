
import asyncio
import threading

import aiohttp
from aiohttp import web
import aiosqlite
import pytest
import pytest_asyncio


# Фикстура event_loop для всех пяти заданий.
# Возвращает цикл событий, в котором выполняется тест.
@pytest_asyncio.fixture
async def event_loop():
    yield asyncio.get_running_loop()


# Задача 1. Проверка успешного результата Future.

async def get_future_result(event_loop):
    future = event_loop.create_future()
    future.set_result("Успешно")
    return await future


@pytest.mark.asyncio
async def test_future_returns_expected_value(event_loop):
    result = await get_future_result(event_loop)

    assert result == "Успешно"


# Задача 2. Проверка ожидаемого исключения Future.

async def get_future_error(event_loop):
    future = event_loop.create_future()
    future.set_exception(ValueError("Ошибка Future"))
    return await future


@pytest.mark.asyncio
async def test_future_raises_expected_exception(event_loop):
    with pytest.raises(ValueError, match="Ошибка Future"):
        await get_future_error(event_loop)


# Задача 3. Проверка асинхронного HTTP-запроса через aiohttp.

async def fetch_data(url):
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            response.raise_for_status()
            return await response.json()


@pytest.mark.asyncio
async def test_http_request_returns_correct_response(event_loop):
    async def handle_request(request):
        return web.json_response({
            "status": "ok",
            "message": "Тестовый ответ"
        })

    app = web.Application()
    app.router.add_get("/api/test", handle_request)

    runner = web.AppRunner(app)
    await runner.setup()

    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()

    try:
        port = site._server.sockets[0].getsockname()[1]
        url = f"http://127.0.0.1:{port}/api/test"

        result = await fetch_data(url)

        assert result["status"] == "ok"
        assert result["message"] == "Тестовый ответ"
    finally:
        await runner.cleanup()


# Задача 4. Проверка добавления записи в SQLite через aiosqlite.

async def add_user(database, username):
    await database.execute(
        "INSERT INTO users (username) VALUES (?)",
        (username,)
    )
    await database.commit()


@pytest.mark.asyncio
async def test_database_adds_new_record(event_loop):
    async with aiosqlite.connect(":memory:") as database:
        await database.execute(
            "CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT)"
        )

        await add_user(database, "async_user")

        async with database.execute(
            "SELECT username FROM users WHERE username = ?",
            ("async_user",)
        ) as cursor:
            result = await cursor.fetchone()

        assert result is not None
        assert result[0] == "async_user"


# Задача 5. Запуск асинхронной функции в отдельном потоке.

async def async_calculation():
    await asyncio.sleep(0.1)
    return 42


async def run_in_separate_thread():
    return await asyncio.to_thread(
        asyncio.run,
        async_calculation()
    )


@pytest.mark.asyncio
async def test_async_function_runs_in_separate_thread(event_loop):
    main_thread_id = threading.get_ident()

    result = await run_in_separate_thread()

    assert result == 42
    assert threading.get_ident() == main_thread_id
