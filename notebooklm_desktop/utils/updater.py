# utils/updater.py
import json
import requests
import sys
import os
import subprocess
from pathlib import Path
from typing import Optional, Tuple
from packaging import version
from PyQt6.QtCore import QObject, pyqtSignal, QThread
from notebooklm_desktop.utils.logger import get_logger

logger = get_logger(__name__)


class UpdateChecker(QThread):
    """Поток для проверки обновлений без блокировки UI."""

    update_available = pyqtSignal(str, str)  # (version, download_url)
    no_update = pyqtSignal()
    error = pyqtSignal(str)

    def __init__(self, current_version: str, update_url: str):
        super().__init__()
        self.current_version = current_version
        self.update_url = update_url

    def run(self):
        try:
            response = requests.get(self.update_url, timeout=5)
            response.raise_for_status()
            data = response.json()

            latest_version = data.get('version')
            download_url = data.get('download_url')

            if latest_version and version.parse(latest_version) > version.parse(self.current_version):
                self.update_available.emit(latest_version, download_url)
            else:
                self.no_update.emit()
        except Exception as e:
            logger.exception("Ошибка проверки обновлений")
            self.error.emit(str(e))


class Updater(QObject):
    """Менеджер обновлений."""

    download_progress = pyqtSignal(int)
    download_complete = pyqtSignal(str)  # path to downloaded file
    install_error = pyqtSignal(str)

    def __init__(self, update_url: str):
        super().__init__()
        self.update_url = update_url
        self.download_path = Path.home() / ".notebooklm" / "updates"
        self.download_path.mkdir(parents=True, exist_ok=True)

    def check_for_updates(self, current_version: str) -> UpdateChecker:
        """Запускает проверку обновлений в отдельном потоке."""
        checker = UpdateChecker(current_version, self.update_url)
        checker.start()
        return checker

    def download_update(self, download_url: str, filename: str) -> 'DownloadThread':
        """Скачивает обновление."""
        thread = DownloadThread(download_url, self.download_path / filename)
        thread.progress.connect(self.download_progress)
        thread.complete.connect(self.download_complete)
        thread.error.connect(self.install_error)
        thread.start()
        return thread

    def install_update(self, filepath: str):
        """Устанавливает обновление (запускает инсталлятор)."""
        try:
            if sys.platform == 'win32':
                # Для Windows запускаем инсталлятор
                subprocess.Popen([filepath, '/SILENT', '/SUPPRESSMSGBOXES'])
            elif sys.platform == 'darwin':
                # Для macOS
                subprocess.Popen(['open', filepath])
            else:
                # Для Linux
                os.chmod(filepath, 0o755)
                subprocess.Popen([filepath])

            # Завершаем текущее приложение
            sys.exit(0)
        except Exception as e:
            logger.exception("Ошибка установки обновления")
            self.install_error.emit(str(e))


class DownloadThread(QThread):
    """Поток для скачивания файла."""

    progress = pyqtSignal(int)
    complete = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, url: str, save_path: Path):
        super().__init__()
        self.url = url
        self.save_path = save_path

    def run(self):
        try:
            response = requests.get(self.url, stream=True)
            response.raise_for_status()

            total_size = int(response.headers.get('content-length', 0))
            block_size = 8192
            downloaded = 0

            with open(self.save_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=block_size):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size:
                            progress = int((downloaded / total_size) * 100)
                            self.progress.emit(progress)

            self.complete.emit(str(self.save_path))
        except Exception as e:
            logger.exception("Ошибка скачивания")
            self.error.emit(str(e))