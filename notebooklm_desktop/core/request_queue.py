# core/request_queue.py
import asyncio
from typing import Callable, Awaitable, TypeVar, Optional
from notebooklm_desktop.utils.logger import get_logger

T = TypeVar('T')
logger = get_logger(__name__)

class RequestQueue:
    """Очередь запросов с ограничением параллельности и повторными попытками."""

    def __init__(self, max_concurrent: int = 3, retry_count: int = 2):
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.retry_count = retry_count
        self._pending_tasks = set()

    async def submit(self, coro_func: Callable[[], Awaitable[T]], retry: Optional[int] = None) -> T:
        """Добавляет задачу в очередь и возвращает результат."""
        retry = retry if retry is not None else self.retry_count
        async with self.semaphore:
            for attempt in range(retry + 1):
                try:
                    result = await coro_func()
                    return result
                except Exception as e:
                    logger.warning(f"Попытка {attempt+1}/{retry+1} не удалась: {e}")
                    if attempt == retry:
                        raise
                    await asyncio.sleep(1 * (attempt + 1))  # exponential backoff
            raise RuntimeError("Не удалось выполнить запрос после всех попыток")