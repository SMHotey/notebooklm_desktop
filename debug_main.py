# debug_main.py
import sys
import asyncio
import traceback
from pathlib import Path

# Добавляем путь
sys.path.insert(0, str(Path(__file__).parent))

from notebooklm_desktop.utils.logger import get_logger
from notebooklm_desktop.core.notebooklm_wrapper import NotebookLMWrapper
from notebooklm_desktop.core.cache_manager import CacheManager
from notebooklm_desktop.utils.config_manager import ConfigManager

logger = get_logger(__name__)


async def debug_login():
    """Отладочная версия входа."""
    try:
        print("1. Инициализация ConfigManager...")
        config = ConfigManager()
        print("✓ ConfigManager OK")

        print("2. Инициализация CacheManager...")
        cache = CacheManager(config)
        print("✓ CacheManager OK")

        print("3. Инициализация NotebookLMWrapper...")
        wrapper = NotebookLMWrapper(cache, config)
        print("✓ NotebookLMWrapper OK")

        print("4. Проверка наличия сессии...")
        client = await wrapper.ensure_client()
        print(f"   client = {client}")

        if client is None:
            print("5. Запуск интерактивного входа...")
            success = await wrapper.login_interactive()
            print(f"   результат входа = {success}")

            if success:
                print("6. Получение списка ноутбуков...")
                notebooks = await wrapper.get_notebooks()
                print(f"   получено {len(notebooks)} ноутбуков")
            else:
                print("❌ Вход не удался")
        else:
            print("✓ Уже есть активная сессия")

    except Exception as e:
        print(f"❌ ОШИБКА: {e}")
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(debug_login())