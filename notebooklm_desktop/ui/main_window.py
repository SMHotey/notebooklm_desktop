# notebooklm_desktop/ui/main_window.py
import asyncio

from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QStackedWidget, QPushButton, QLabel, QFrame)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QFont
import qtawesome as qta
from notebooklm_desktop.utils.logger import get_logger
from notebooklm_desktop.ui.resources import get_style_sheet, LIGHT_THEME, DARK_THEME
from notebooklm_desktop.ui.widgets.gradient_widget import GradientWidget
from notebooklm_desktop.ui.notebooks_page import NotebooksPage
from notebooklm_desktop.ui.chat_page import ChatPage
from notebooklm_desktop.ui.settings_page import SettingsPage
from notebooklm_desktop.ui.login_dialog import LoginDialog
from notebooklm_desktop.utils.hotkey_manager import HotkeyManager
from notebooklm_desktop.ui.system_tray import SystemTray

logger = get_logger(__name__)


class MainWindow(QMainWindow):
    """Главное окно приложения."""

    def __init__(self, wrapper, db, config, updater):
        super().__init__()
        self.wrapper = wrapper
        self.db = db
        self.config = config
        self.updater = updater
        self.theme = config.get_theme()
        self.current_notebook_id = None
        self.current_notebook_title = ""

        self.setWindowTitle("NotebookLM Desktop")
        self.setMinimumSize(1200, 800)

        # Создаём центральный виджет с градиентом
        colors = LIGHT_THEME if self.theme == "light" else DARK_THEME
        self.central_gradient = GradientWidget(self, colors["bg_primary"], colors["bg_secondary"])
        self.setCentralWidget(self.central_gradient)

        # Создаём UI
        self.setup_ui()

        # Применяем тему
        self.apply_theme()

        # Инициализируем менеджер горячих клавиш
        self.hotkey_manager = HotkeyManager(self)
        self.hotkey_manager.register_all(self)
        self.hotkey_manager.show_window.connect(self.show)
        self.hotkey_manager.hide_window.connect(self.hide)

        # Инициализируем системный трей
        if config.get("tray_icon", True):
            self.tray_icon = SystemTray(self)
            self.tray_icon.show_window.connect(self.show)
            self.tray_icon.hide_window.connect(self.hide)
            self.tray_icon.quit_app.connect(self.close)
            self.tray_icon.set_theme(self.theme)
            self.tray_icon.show()

        # Подключаем сигналы
        self.notebooks_page.notebook_selected.connect(self.on_notebook_selected)
        self.notebooks_page.notebook_selected_for_chat.connect(self.open_chat_with_notebook)
        self.chat_page.back_to_notebooks.connect(self.show_notebooks_page)
        self.settings_page.theme_changed.connect(self.set_theme)
        self.settings_page.logout_requested.connect(self.logout)

        # Показываем страницу ноутбуков по умолчанию
        self.show_notebooks_page()

    def setup_ui(self):
        """Создаёт все UI компоненты."""
        # Основной горизонтальный layout
        main_layout = QHBoxLayout(self.central_gradient)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Левая боковая панель
        self.sidebar = self.create_sidebar()
        main_layout.addWidget(self.sidebar)

        # Разделитель
        colors = LIGHT_THEME if self.theme == "light" else DARK_THEME
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.VLine)
        separator.setStyleSheet(f"background-color: {colors['border'].name()};")
        separator.setFixedWidth(1)
        main_layout.addWidget(separator)

        # Правая область со стеком страниц
        self.stacked_widget = QStackedWidget()
        main_layout.addWidget(self.stacked_widget, stretch=1)

        # Создаём страницы - передаём все необходимые аргументы
        self.notebooks_page = NotebooksPage(self.wrapper, self.config, self.theme)  # Добавлен config
        self.chat_page = ChatPage(self.wrapper, self.db, self.theme)
        self.settings_page = SettingsPage(self.wrapper, self.theme)

        self.stacked_widget.addWidget(self.notebooks_page)
        self.stacked_widget.addWidget(self.chat_page)
        self.stacked_widget.addWidget(self.settings_page)

    def create_sidebar(self):
        """Создаёт боковую панель с кнопками навигации."""
        sidebar = QFrame()
        sidebar.setFixedWidth(100)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(10, 20, 10, 20)
        layout.setSpacing(15)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Кнопка "Ноутбуки"
        self.btn_notebooks = self.create_nav_button("fa5s.book", "Ноутбуки")
        self.btn_notebooks.clicked.connect(self.show_notebooks_page)
        layout.addWidget(self.btn_notebooks)

        # Кнопка "Чат"
        self.btn_chat = self.create_nav_button("fa5s.comment", "Чат")
        self.btn_chat.clicked.connect(self.show_chat_page)
        layout.addWidget(self.btn_chat)

        # Кнопка "Настройки"
        self.btn_settings = self.create_nav_button("fa5s.cog", "Настройки")
        self.btn_settings.clicked.connect(self.show_settings_page)
        layout.addWidget(self.btn_settings)

        # Растяжка внизу
        layout.addStretch()

        # Текущий ноутбук (отображается внизу)
        self.current_notebook_label = QLabel("Ноутбук не выбран")
        self.current_notebook_label.setWordWrap(True)
        self.current_notebook_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.current_notebook_label.setStyleSheet("font-size: 10px; padding: 5px;")
        layout.addWidget(self.current_notebook_label)

        return sidebar

    def create_nav_button(self, icon_name, text):
        """Создаёт кнопку навигации с иконкой и текстом."""
        button = QPushButton()
        button.setFixedSize(80, 80)

        # Вертикальный layout внутри кнопки
        layout = QVBoxLayout(button)
        layout.setContentsMargins(5, 10, 5, 5)
        layout.setSpacing(5)

        colors = LIGHT_THEME if self.theme == "light" else DARK_THEME
        icon = qta.icon(icon_name, color=colors['text_primary'].name())

        # Иконка
        icon_label = QLabel()
        icon_label.setPixmap(icon.pixmap(QSize(32, 32)))
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_label)

        # Текст
        text_label = QLabel(text)
        text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        text_label.setStyleSheet("font-size: 10px;")
        layout.addWidget(text_label)

        # Стиль кнопки
        button.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                border: none;
                border-radius: 8px;
                color: {colors['text_primary'].name()};
            }}
            QPushButton:hover {{
                background-color: {colors['accent'].name()};
            }}
            QPushButton:hover QLabel {{
                color: white;
            }}
            QPushButton:pressed {{
                background-color: {colors['accent_hover'].name()};
            }}
        """)

        return button

    def apply_theme(self):
        """Применяет текущую тему к интерфейсу."""
        colors = LIGHT_THEME if self.theme == "light" else DARK_THEME

        # Обновляем градиент
        self.central_gradient.color_start = colors["bg_primary"]
        self.central_gradient.color_end = colors["bg_secondary"]
        self.central_gradient.update()

        # Обновляем стиль для всего окна
        self.setStyleSheet(get_style_sheet(self.theme))

        # Обновляем цвета на кнопках
        self.btn_notebooks = self.update_button_style(self.btn_notebooks, colors)
        self.btn_chat = self.update_button_style(self.btn_chat, colors)
        self.btn_settings = self.update_button_style(self.btn_settings, colors)

        # Обновляем метку текущего ноутбука
        self.current_notebook_label.setStyleSheet(
            f"color: {colors['text_secondary'].name()}; font-size: 10px; padding: 5px;"
        )

        # Обновляем тему на страницах
        self.notebooks_page.set_theme(self.theme)
        self.chat_page.set_theme(self.theme)
        self.settings_page.set_theme(self.theme)

        # Обновляем трей
        if hasattr(self, 'tray_icon'):
            self.tray_icon.set_theme(self.theme)

    def update_button_style(self, button, colors):
        """Обновляет стиль кнопки при смене темы."""
        button.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                border: none;
                border-radius: 8px;
                color: {colors['text_primary'].name()};
            }}
            QPushButton:hover {{
                background-color: {colors['accent'].name()};
            }}
            QPushButton:hover QLabel {{
                color: white;
            }}
            QPushButton:pressed {{
                background-color: {colors['accent_hover'].name()};
            }}
        """)
        return button

    def set_theme(self, theme):
        """Устанавливает тему оформления."""
        self.theme = theme
        self.config.set_theme(theme)
        self.apply_theme()

    def show_notebooks_page(self):
        """Показывает страницу ноутбуков."""
        self.stacked_widget.setCurrentWidget(self.notebooks_page)
        self.update_current_notebook_display()

    def show_chat_page(self):
        """Показывает страницу чата."""
        if not self.current_notebook_id:
            self.notebooks_page.show_info("Сначала выберите ноутбук для чата.")
            self.show_notebooks_page()
            return
        self.stacked_widget.setCurrentWidget(self.chat_page)
        self.chat_page.set_notebook(self.current_notebook_id, self.current_notebook_title)
        self.update_current_notebook_display()

    def show_settings_page(self):
        """Показывает страницу настроек."""
        self.stacked_widget.setCurrentWidget(self.settings_page)
        self.update_current_notebook_display()

    def on_notebook_selected(self, notebook_id, notebook_title):
        """Обрабатывает выбор ноутбука."""
        self.current_notebook_id = notebook_id
        self.current_notebook_title = notebook_title
        self.update_current_notebook_display()

    def open_chat_with_notebook(self, notebook_id, notebook_title):
        """Открывает чат с выбранным ноутбуком."""
        self.current_notebook_id = notebook_id
        self.current_notebook_title = notebook_title
        self.show_chat_page()

    def update_current_notebook_display(self):
        """Обновляет отображение текущего ноутбука в боковой панели."""
        if self.current_notebook_id:
            display_title = self.current_notebook_title
            if len(display_title) > 15:
                display_title = display_title[:12] + "..."
            self.current_notebook_label.setText(f"Текущий:\n{display_title}")
        else:
            self.current_notebook_label.setText("Ноутбук не выбран")

    async def logout(self):
        """Выход из аккаунта."""
        await self.wrapper.logout()
        # Показываем диалог логина
        login_dialog = LoginDialog(self, self.theme)
        login_dialog.login_requested.connect(lambda: asyncio.create_task(self.perform_login(login_dialog)))
        if login_dialog.exec() == LoginDialog.DialogCode.Accepted:
            await self.notebooks_page.load_notebooks()
            self.show_notebooks_page()
        else:
            self.close()

    async def perform_login(self, dialog):
        """Выполняет вход."""
        success = await self.wrapper.login_interactive()
        if success:
            dialog.login_succeeded()
        else:
            dialog.login_failed("Не удалось выполнить вход. Попробуйте снова.")

    def show_update_notification(self, version, url):
        """Показывает уведомление о доступном обновлении."""
        from PyQt6.QtWidgets import QMessageBox
        reply = QMessageBox.question(
            self,
            "Доступно обновление",
            f"Доступна новая версия {version}. Скачать и установить?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            # Здесь логика скачивания обновления
            pass