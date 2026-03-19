# ui/system_tray.py
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu, QApplication
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtCore import pyqtSignal, QObject
import qtawesome as qta
from notebooklm_desktop.utils.logger import get_logger

logger = get_logger(__name__)


class SystemTray(QSystemTrayIcon):
    """Системный трей с меню."""

    show_window = pyqtSignal()
    hide_window = pyqtSignal()
    quit_app = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)

        # Иконка для трея
        icon = qta.icon('fa5s.book', color='white')
        self.setIcon(icon)
        self.setToolTip("NotebookLM Desktop")

        # Создаём меню
        self.menu = QMenu()

        self.show_action = QAction("Показать окно", self)
        self.show_action.triggered.connect(self.show_window.emit)
        self.menu.addAction(self.show_action)

        self.hide_action = QAction("Скрыть окно", self)
        self.hide_action.triggered.connect(self.hide_window.emit)
        self.menu.addAction(self.hide_action)

        self.menu.addSeparator()

        self.quit_action = QAction("Выход", self)
        self.quit_action.triggered.connect(self.quit_app.emit)
        self.menu.addAction(self.quit_action)

        self.setContextMenu(self.menu)

        # Обработка клика по иконке
        self.activated.connect(self.on_activated)

    def on_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_window.emit()

    def set_theme(self, theme: str):
        """Обновляет цвета меню при смене темы."""
        if theme == "dark":
            self.menu.setStyleSheet("""
                QMenu {
                    background-color: #2d2d2d;
                    color: white;
                    border: 1px solid #555;
                }
                QMenu::item:selected {
                    background-color: #0078d4;
                }
            """)
        else:
            self.menu.setStyleSheet("""
                QMenu {
                    background-color: white;
                    color: black;
                    border: 1px solid #ccc;
                }
                QMenu::item:selected {
                    background-color: #0078d4;
                    color: white;
                }
            """)