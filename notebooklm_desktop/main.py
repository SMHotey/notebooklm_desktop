# main.py
import sys
import asyncio
from pathlib import Path

# Добавляем путь
sys.path.insert(0, str(Path(__file__).parent))

from PyQt6.QtWidgets import QApplication, QMessageBox
from qasync import QEventLoop

from notebooklm_desktop.utils.logger import get_logger
from notebooklm_desktop.core.notebooklm_wrapper import NotebookLMWrapper
from notebooklm_desktop.core.database import Database
from notebooklm_desktop.core.cache_manager import CacheManager
from notebooklm_desktop.utils.config_manager import ConfigManager
from notebooklm_desktop.utils.updater import Updater
from notebooklm_desktop.ui.main_window import MainWindow
from notebooklm_desktop.ui.login_dialog import LoginDialog
import notebooklm_desktop.version as version

logger = get_logger(__name__)


async def main():
    app = QApplication(sys.argv)
    app.setApplicationName("NotebookLM Desktop")
    app.setApplicationVersion(version.VERSION)

    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    # Инициализация менеджера конфигурации
    config = ConfigManager()

    # Инициализация базы данных
    db = Database()

    # Инициализация кэша
    cache = CacheManager(config)

    # Инициализация обёртки NotebookLM
    wrapper = NotebookLMWrapper(cache, config)

    # Инициализация менеджера обновлений
    updater = Updater(version.UPDATE_URL)

    # Проверяем наличие сессии
    try:
        client = await wrapper.ensure_client()
        if client is None:
            # Сессии нет, показываем диалог с предложением запустить помощника
            reply = QMessageBox.question(
                None,
                "Вход в NotebookLM",
                "Файл сессии не найден.\n\n"
                "Хотите запустить помощник входа?\n"
                "(Откроется отдельное окно с инструкциями)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                success = await wrapper.login_interactive()
                if not success:
                    QMessageBox.critical(
                        None,
                        "Ошибка",
                        "Не удалось выполнить вход. Попробуйте ещё раз."
                    )
                    return
            else:
                return

    except Exception as e:
        logger.exception("Ошибка при инициализации клиента")
        QMessageBox.critical(
            None,
            "Ошибка",
            f"Произошла ошибка: {str(e)}"
        )
        return

    # После успешного входа создаём главное окно
    window = MainWindow(wrapper, db, config, updater)
    window.show()

    # Проверка обновлений, если включено
    if config.get("check_updates", True):
        asyncio.create_task(check_for_updates(updater, window))

    # Загружаем ноутбуки асинхронно
    await window.notebooks_page.load_notebooks()

    with loop:
        loop.run_forever()


async def check_for_updates(updater, window):
    checker = updater.check_for_updates(version.VERSION)
    checker.update_available.connect(lambda v, url: window.show_update_notification(v, url))


if __name__ == "__main__":
    asyncio.run(main())