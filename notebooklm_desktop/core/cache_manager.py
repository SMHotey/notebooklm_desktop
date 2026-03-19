# core/cache_manager.py
import pickle
import time
from pathlib import Path
from typing import List, Optional, Any
from notebooklm_desktop.utils.logger import get_logger
from notebooklm_desktop.utils.config_manager import ConfigManager

logger = get_logger(__name__)

class CacheManager:
    """Менеджер кэша для хранения данных ноутбуков и других объектов."""

    CACHE_DIR = Path.home() / ".notebooklm" / "cache"

    def __init__(self, config: ConfigManager, ttl_seconds: int = 300):
        self.config = config
        self.ttl_seconds = ttl_seconds
        self.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        self._memory_cache: dict[str, Any] = {}
        self._memory_timestamps: dict[str, float] = {}

    def _get_cache_path(self, key: str) -> Path:
        return self.CACHE_DIR / f"{key}.pkl"

    def _is_fresh(self, key: str) -> bool:
        """Проверяет, не устарел ли кэш в памяти."""
        if key in self._memory_timestamps:
            age = time.time() - self._memory_timestamps[key]
            return age < self.ttl_seconds
        return False

    def get(self, key: str, allow_stale: bool = False) -> Optional[Any]:
        """Возвращает объект из кэша (сначала память, потом диск)."""
        # Память
        if key in self._memory_cache and self._is_fresh(key):
            logger.debug(f"Кэш hit (memory) для {key}")
            return self._memory_cache[key]

        # Диск
        cache_file = self._get_cache_path(key)
        if cache_file.exists():
            try:
                with open(cache_file, 'rb') as f:
                    data = pickle.load(f)
                # Проверяем время модификации
                mtime = cache_file.stat().st_mtime
                if time.time() - mtime < self.ttl_seconds or allow_stale:
                    # Загружаем в память
                    self._memory_cache[key] = data
                    self._memory_timestamps[key] = mtime
                    logger.debug(f"Кэш hit (disk) для {key}")
                    return data
                else:
                    logger.debug(f"Кэш на диске для {key} устарел")
            except Exception as e:
                logger.exception(f"Ошибка чтения кэша {key}: {e}")

        return None

    def set(self, key: str, value: Any):
        """Сохраняет объект в кэш (память и диск)."""
        self._memory_cache[key] = value
        self._memory_timestamps[key] = time.time()
        try:
            cache_file = self._get_cache_path(key)
            with open(cache_file, 'wb') as f:
                pickle.dump(value, f)
            logger.debug(f"Кэш сохранён для {key}")
        except Exception as e:
            logger.exception(f"Ошибка записи кэша {key}: {e}")

    def invalidate(self, key: str):
        """Инвалидирует кэш по ключу."""
        if key in self._memory_cache:
            del self._memory_cache[key]
        if key in self._memory_timestamps:
            del self._memory_timestamps[key]
        cache_file = self._get_cache_path(key)
        if cache_file.exists():
            cache_file.unlink()
        logger.debug(f"Кэш инвалидирован для {key}")

    def clear_all(self):
        """Очищает весь кэш."""
        self._memory_cache.clear()
        self._memory_timestamps.clear()
        for f in self.CACHE_DIR.glob("*.pkl"):
            f.unlink()
        logger.info("Весь кэш очищен")

    # Специализированные методы для ноутбуков
    def get_notebooks(self, allow_stale: bool = False) -> Optional[List]:
        return self.get("notebooks", allow_stale)

    def set_notebooks(self, notebooks: List):
        self.set("notebooks", notebooks)

    def invalidate_notebooks(self):
        self.invalidate("notebooks")