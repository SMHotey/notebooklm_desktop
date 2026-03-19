# utils/hotkey_manager.py
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import QApplication
from notebooklm_desktop.utils.logger import get_logger

logger = get_logger(__name__)

class HotkeyManager(QObject):
    """Менеджер глобальных горячих клавиш."""

    # Сигналы для различных действий
    new_notebook = pyqtSignal()
    focus_search = pyqtSignal()
    new_chat = pyqtSignal()
    toggle_theme = pyqtSignal()
    show_window = pyqtSignal()
    hide_window = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.shortcuts = {}

    def register_all(self, parent_widget):
        """Регистрирует все горячие клавиши."""

        # Ctrl+N - новый ноутбук
        self._register("Ctrl+N", self.new_notebook, parent_widget)

        # Ctrl+F - фокус на поиск
        self._register("Ctrl+F", self.focus_search, parent_widget)

        # Ctrl+T - новый чат
        self._register("Ctrl+T", self.new_chat, parent_widget)

        # Ctrl+Shift+T - переключение темы
        self._register("Ctrl+Shift+T", self.toggle_theme, parent_widget)

        # Ctrl+Q - выход
        self._register("Ctrl+Q", QApplication.quit, parent_widget)

        # Alt+Space - показать/скрыть окно
        self._register("Alt+Space", self.toggle_window, parent_widget)

        logger.info("Горячие клавиши зарегистрированы")

    def _register(self, key_sequence, callback, parent):
        """Регистрирует одну горячую клавишу."""
        shortcut = QShortcut(QKeySequence(key_sequence), parent)
        shortcut.activated.connect(callback)
        self.shortcuts[key_sequence] = shortcut

    def toggle_window(self):
        """Переключает видимость главного окна."""
        if self.parent().isVisible():
            self.hide_window.emit()
        else:
            self.show_window.emit()

    def set_enabled(self, enabled: bool):
        """Включает/отключает все горячие клавиши."""
        for shortcut in self.shortcuts.values():
            shortcut.setEnabled(enabled)