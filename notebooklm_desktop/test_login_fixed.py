# test_login_fixed.py
import asyncio
import sys
from pathlib import Path

# Добавляем путь к проекту
sys.path.insert(0, str(Path(__file__).parent))

from notebooklm_desktop.core.notebooklm_wrapper import NotebookLMWrapper
from notebooklm_desktop.core.cache_manager import CacheManager
from notebooklm_desktop.utils.config_manager import ConfigManager


async def test_login():
    print("Инициализация компонентов...")
    config = ConfigManager()
    cache = CacheManager(config)
    wrapper = NotebookLMWrapper(cache, config)

    print("Запуск интерактивного входа...")
    print("Должен открыться браузер для входа в Google...")

    success = await wrapper.login_interactive()

    if success:
        print("✅ Вход выполнен успешно!")

        # Проверяем, что можем получить ноутбуки
        try:
            notebooks = await wrapper.get_notebooks()
            print(f"✅ Получено {len(notebooks)} ноутбуков")
            for nb in notebooks[:3]:  # Покажем первые 3
                print(f"  - {nb.title} (ID: {nb.id})")
        except Exception as e:
            print(f"❌ Ошибка получения ноутбуков: {e}")
    else:
        print("❌ Ошибка входа")


if __name__ == "__main__":
    asyncio.run(test_login())