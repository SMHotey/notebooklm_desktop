# utils/async_helpers.py
from qasync import asyncSlot
import asyncio
from functools import wraps

# Реэкспорт
__all__ = ['asyncSlot', 'async_task', 'run_async']

def async_task(func):
    """Декоратор для запуска асинхронной функции как задачи в текущем цикле событий."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        loop = asyncio.get_event_loop()
        return loop.create_task(func(*args, **kwargs))
    return wrapper

def run_async(coro):
    """Запускает корутину в текущем цикле событий и возвращает Future."""
    loop = asyncio.get_event_loop()
    return loop.create_task(coro)