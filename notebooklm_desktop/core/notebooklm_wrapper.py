# notebooklm_desktop/core/notebooklm_wrapper.py
import asyncio
import subprocess
import sys
from typing import List, Optional
from notebooklm import NotebookLMClient, Notebook, AskResult

from notebooklm_desktop.utils.logger import get_logger
from notebooklm_desktop.core.session_manager import SessionManager
from notebooklm_desktop.core.cache_manager import CacheManager
from notebooklm_desktop.core.request_queue import RequestQueue
from notebooklm_desktop.utils.config_manager import ConfigManager

logger = get_logger(__name__)


class NotebookLMWrapper:
    def __init__(self, cache_manager: CacheManager, config: ConfigManager):
        self._client: Optional[NotebookLMClient] = None
        self._authenticated = False
        self.cache = cache_manager
        self.config = config
        self.request_queue = RequestQueue(max_concurrent=3)
        self._lock = asyncio.Lock()

    async def ensure_client(self) -> Optional[NotebookLMClient]:
        async with self._lock:
            if self._client is None:
                storage_path = SessionManager.SESSION_FILE
                if storage_path.exists():
                    try:
                        self._client = await NotebookLMClient.from_storage(str(storage_path))
                        self._authenticated = True
                        logger.info("Клиент инициализирован из сохранённой сессии")
                    except Exception as e:
                        logger.exception(f"Ошибка загрузки сессии: {e}")
                        self._client = None
                        self._authenticated = False
                else:
                    logger.info("Сохранённая сессия не найдена")
            return self._client

    async def login_interactive(self) -> bool:
        """Запускает отдельный помощник входа."""
        try:
            logger.info("Запуск помощника входа")

            # Путь к скрипту помощника
            import sys
            from pathlib import Path
            helper_path = Path(__file__).parent.parent.parent / "login_helper.py"

            if not helper_path.exists():
                logger.error(f"Помощник не найден: {helper_path}")
                return False

            # Запускаем помощника в отдельном процессе
            process = subprocess.Popen([sys.executable, str(helper_path)])

            # Ждём завершения помощника
            process.wait()

            # Проверяем, создан ли файл сессии
            if SessionManager.SESSION_FILE.exists():
                self._client = await NotebookLMClient.from_storage(str(SessionManager.SESSION_FILE))
                self._authenticated = True
                logger.info("Сессия загружена после работы помощника")
                return True
            else:
                logger.error("Файл сессии не найден после работы помощника")
                return False

        except Exception as e:
            logger.exception(f"Ошибка при запуске помощника: {e}")
            return False

    async def get_notebooks(self, force_refresh: bool = False) -> List[Notebook]:
        client = await self.ensure_client()
        if not client:
            raise Exception("Клиент не аутентифицирован")

        if not force_refresh:
            cached = self.cache.get_notebooks()
            if cached is not None:
                return cached

        async def fetch():
            if callable(client.notebooks):
                notebooks = await client.notebooks()
            else:
                notebooks = client.notebooks
            return notebooks

        try:
            notebooks = await self.request_queue.submit(fetch)
            self.cache.set_notebooks(notebooks)
            return notebooks
        except Exception as e:
            logger.exception("Ошибка получения ноутбуков")
            stale = self.cache.get_notebooks(allow_stale=True)
            if stale:
                return stale
            raise

    async def create_notebook(self, title: str) -> Notebook:
        """Создаёт новый ноутбук."""
        client = await self.ensure_client()
        if not client:
            raise Exception("Клиент не аутентифицирован")

        async def create():
            return await client.create_notebook(title=title)

        try:
            notebook = await self.request_queue.submit(create)
            self.cache.invalidate_notebooks()
            logger.info(f"Создан ноутбук: {title} (ID: {notebook.id})")
            return notebook
        except Exception as e:
            logger.exception(f"Ошибка создания ноутбука: {e}")
            raise

    async def delete_notebook(self, notebook_id: str):
        """Удаляет ноутбук по ID."""
        client = await self.ensure_client()
        if not client:
            raise Exception("Клиент не аутентифицирован")

        async def delete():
            notebooks = await self.get_notebooks(force_refresh=True)
            notebook = next((nb for nb in notebooks if nb.id == notebook_id), None)
            if not notebook:
                raise ValueError(f"Ноутбук с ID {notebook_id} не найден")
            await notebook.delete()

        try:
            await self.request_queue.submit(delete)
            self.cache.invalidate_notebooks()
            logger.info(f"Удалён ноутбук ID: {notebook_id}")
        except Exception as e:
            logger.exception(f"Ошибка удаления ноутбука: {e}")
            raise

    async def ask(self, notebook_id: str, message: str) -> AskResult:
        """Отправляет сообщение в чат с ноутбуком."""
        client = await self.ensure_client()
        if not client:
            raise Exception("Клиент не аутентифицирован")

        async def ask_query():
            notebooks = await self.get_notebooks()
            notebook = next((nb for nb in notebooks if nb.id == notebook_id), None)
            if not notebook:
                raise ValueError(f"Ноутбук с ID {notebook_id} не найден")
            return await notebook.ask(message)

        try:
            result = await self.request_queue.submit(ask_query)
            logger.info(f"Ответ получен от ноутбука {notebook_id}")
            return result
        except Exception as e:
            logger.exception(f"Ошибка при отправке сообщения: {e}")
            raise

    async def logout(self):
        """Выход из аккаунта: удаляет сессию."""
        SessionManager.delete_session()
        self._client = None
        self._authenticated = False
        self.cache.clear_all()
        logger.info("Выполнен выход из аккаунта")