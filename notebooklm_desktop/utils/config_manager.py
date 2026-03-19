# notebooklm_desktop/utils/config_manager.py
import json
from pathlib import Path
from typing import Any, Dict, Optional
from cryptography.fernet import Fernet
from notebooklm_desktop.utils.logger import get_logger

logger = get_logger(__name__)

class ConfigManager:
    """Управление конфигурацией приложения с возможностью шифрования чувствительных данных."""

    CONFIG_DIR = Path.home() / ".notebooklm"
    CONFIG_FILE = CONFIG_DIR / "config.json"
    KEY_FILE = CONFIG_DIR / "key.key"

    def __init__(self):
        self.config_dir = self.CONFIG_DIR
        self.config_file = self.CONFIG_FILE
        self.key_file = self.KEY_FILE
        self._ensure_dirs()
        self._fernet = None
        self._config = self._load_config()

    def _ensure_dirs(self):
        self.config_dir.mkdir(parents=True, exist_ok=True)

    def _get_or_create_key(self) -> bytes:
        if self.key_file.exists():
            with open(self.key_file, 'rb') as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(self.key_file, 'wb') as f:
                f.write(key)
            return key

    def _get_fernet(self) -> Fernet:
        if self._fernet is None:
            key = self._get_or_create_key()
            self._fernet = Fernet(key)
        return self._fernet

    def _load_config(self) -> Dict[str, Any]:
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.exception(f"Ошибка загрузки конфига: {e}")
        return {
            "theme": "light",
            "auto_login": True,
            "check_updates": True,
            "hotkeys_enabled": True,
            "tray_icon": True,
            "language": "ru"
        }

    def _save_config(self):
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self._config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.exception(f"Ошибка сохранения конфига: {e}")

    def get(self, key: str, default=None) -> Any:
        return self._config.get(key, default)

    def set(self, key: str, value: Any):
        self._config[key] = value
        self._save_config()

    def get_theme(self) -> str:
        """Возвращает текущую тему оформления."""
        return self.get("theme", "light")

    def set_theme(self, theme: str):
        """Устанавливает тему оформления."""
        self.set("theme", theme)

    def get_secure(self, key: str, default=None) -> Optional[str]:
        encrypted = self._config.get(key)
        if encrypted:
            try:
                fernet = self._get_fernet()
                return fernet.decrypt(encrypted.encode()).decode()
            except Exception as e:
                logger.exception(f"Ошибка расшифровки {key}: {e}")
        return default

    def set_secure(self, key: str, value: str):
        fernet = self._get_fernet()
        encrypted = fernet.encrypt(value.encode()).decode()
        self._config[key] = encrypted
        self._save_config()

    def delete(self, key: str):
        if key in self._config:
            del self._config[key]
            self._save_config()