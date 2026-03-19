# notebooklm_desktop/core/session_manager.py
import json
from pathlib import Path
from typing import Optional, Dict, Any
from notebooklm_desktop.utils.logger import get_logger

logger = get_logger(__name__)


class SessionManager:
    """Управление сохранённой сессией NotebookLM."""

    SESSION_DIR = Path.home() / ".notebooklm"
    SESSION_FILE = SESSION_DIR / "storage_state.json"

    @classmethod
    def ensure_session_dir(cls):
        """Создаёт директорию для сессии, если её нет."""
        cls.SESSION_DIR.mkdir(exist_ok=True, parents=True)
        logger.debug(f"Директория сессии: {cls.SESSION_DIR}")

    @classmethod
    def save_storage_state(cls, storage_state: Dict[str, Any]):
        """Сохраняет состояние хранилища (сессию) в файл."""
        cls.ensure_session_dir()
        try:
            with open(cls.SESSION_FILE, "w", encoding="utf-8") as f:
                json.dump(storage_state, f, indent=2, ensure_ascii=False)
            logger.info(f"✅ Сессия сохранена в {cls.SESSION_FILE}")

            # Проверяем, что файл создан
            if cls.SESSION_FILE.exists():
                logger.info(f"   Размер файла: {cls.SESSION_FILE.stat().st_size} байт")
            else:
                logger.error("❌ Файл не создан после записи!")

        except Exception as e:
            logger.exception(f"Ошибка сохранения сессии: {e}")

    @classmethod
    def load_storage_state(cls) -> Optional[Dict[str, Any]]:
        """Загружает состояние хранилища из файла."""
        if cls.SESSION_FILE.exists():
            try:
                with open(cls.SESSION_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                logger.info(f"✅ Сессия загружена из {cls.SESSION_FILE}")
                return data
            except Exception as e:
                logger.exception(f"Ошибка загрузки сессии: {e}")
        else:
            logger.info(f"Файл сессии не найден: {cls.SESSION_FILE}")
        return None

    @classmethod
    def delete_session(cls):
        """Удаляет файл сессии."""
        if cls.SESSION_FILE.exists():
            try:
                cls.SESSION_FILE.unlink()
                logger.info(f"Сессия удалена: {cls.SESSION_FILE}")
            except Exception as e:
                logger.exception(f"Ошибка удаления сессии: {e}")