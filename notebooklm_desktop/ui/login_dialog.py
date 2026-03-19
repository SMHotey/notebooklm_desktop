from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QHBoxLayout
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from notebooklm_desktop.utils import logger
from notebooklm_desktop.ui.widgets.gradient_widget import GradientWidget
from notebooklm_desktop.ui.widgets.animated_button import AnimatedButton
from notebooklm_desktop.ui.resources import LIGHT_THEME, DARK_THEME

class LoginDialog(QDialog):
    """Диалог входа в аккаунт Google для NotebookLM."""

    login_requested = pyqtSignal()  # Сигнал о начале входа
    login_success = pyqtSignal()    # Сигнал об успешном входе

    def __init__(self, parent=None, theme="light"):
        super().__init__(parent)
        self.theme = theme
        self.setWindowTitle("Вход в NotebookLM")
        self.setFixedSize(500, 300)
        self.setModal(True)

        # Создаем градиентный фон
        colors = LIGHT_THEME if theme == "light" else DARK_THEME
        self.gradient_widget = GradientWidget(self, colors["bg_primary"], colors["bg_secondary"])
        self.gradient_widget.setGeometry(0, 0, 500, 300)

        layout = QVBoxLayout(self.gradient_widget)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)

        # Заголовок
        title = QLabel("Добро пожаловать в NotebookLM Desktop")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_font = QFont("Segoe UI", 16, QFont.Weight.Bold)
        title.setFont(title_font)
        title.setStyleSheet(f"color: {colors['text_primary'].name()};")
        layout.addWidget(title)

        # Описание
        desc = QLabel("Для работы с приложением необходимо войти в ваш Google-аккаунт.\n"
                      "Нажмите кнопку «Войти», чтобы открыть браузер и выполнить аутентификацию.")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setWordWrap(True)
        desc_font = QFont("Segoe UI", 10)
        desc.setFont(desc_font)
        desc.setStyleSheet(f"color: {colors['text_secondary'].name()};")
        layout.addWidget(desc)

        # Кнопка входа
        self.login_btn = AnimatedButton("Войти", theme=self.theme)
        self.login_btn.clicked.connect(self.on_login_clicked)
        layout.addWidget(self.login_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        # Сообщение об ошибке (по умолчанию скрыто)
        self.error_label = QLabel("")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.setStyleSheet(f"color: {colors['error'].name()};")
        self.error_label.hide()
        layout.addWidget(self.error_label)

        # Индикатор загрузки (можно заменить на QProgressBar)
        self.loading_label = QLabel("Выполняется вход, пожалуйста, подождите...")
        self.loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.loading_label.hide()
        layout.addWidget(self.loading_label)

    def on_login_clicked(self):
        logger.debug("Login button clicked, emitting login_requested")
        self.error_label.hide()
        self.loading_label.show()
        self.login_btn.setEnabled(False)
        self.login_requested.emit()

    def login_failed(self, error_msg):
        self.loading_label.hide()
        self.login_btn.setEnabled(True)
        self.error_label.setText(f"Ошибка входа: {error_msg}")
        self.error_label.show()

    def login_succeeded(self):
        self.accept()
        self.login_success.emit()

    def set_theme(self, theme):
        self.theme = theme
        colors = LIGHT_THEME if theme == "light" else DARK_THEME
        self.gradient_widget.color_start = colors["bg_primary"]
        self.gradient_widget.color_end = colors["bg_secondary"]
        self.gradient_widget.update()
        self.login_btn.set_theme(theme)
        self.error_label.setStyleSheet(f"color: {colors['error'].name()};")
        # Обновляем цвета других виджетов при необходимости