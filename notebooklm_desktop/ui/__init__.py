# notebooklm_desktop/ui/__init__.py
from .main_window import MainWindow
from .login_dialog import LoginDialog
from .notebooks_page import NotebooksPage
from .chat_page import ChatPage
from .settings_page import SettingsPage
from .system_tray import SystemTray

__all__ = ['MainWindow', 'LoginDialog', 'NotebooksPage', 'ChatPage', 'SettingsPage', 'SystemTray']