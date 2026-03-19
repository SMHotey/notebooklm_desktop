# ui/settings_page.py
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                             QRadioButton, QButtonGroup, QMessageBox, QCheckBox,
                             QSpinBox, QGroupBox)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from notebooklm_desktop.utils.logger import get_logger
from notebooklm_desktop.utils.async_helpers import asyncSlot
from notebooklm_desktop.ui.widgets.animated_button import AnimatedButton
from notebooklm_desktop.ui.resources import LIGHT_THEME, DARK_THEME
from notebooklm_desktop import version

logger = get_logger(__name__)

class SettingsPage(QWidget):
    """Страница настроек."""

    theme_changed = pyqtSignal(str)  # "light" или "dark"
    logout_requested = pyqtSignal()

    def __init__(self, wrapper, config, theme="light"):
        super().__init__()
        self.wrapper = wrapper
        self.config = config
        self.theme = theme

        self.setup_ui()
        self.apply_theme()
        self.load_settings()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # Заголовок
        title = QLabel("Настройки")
        title_font = QFont("Segoe UI", 18, QFont.Weight.Bold)
        title.setFont(title_font)
        main_layout.addWidget(title)

        # Группа "Оформление"
        appearance_group = QGroupBox("Оформление")
        appearance_layout = QVBoxLayout()

        theme_label = QLabel("Тема:")
        appearance_layout.addWidget(theme_label)

        theme_layout = QHBoxLayout()
        self.light_radio = QRadioButton("Светлая")
        self.dark_radio = QRadioButton("Тёмная")
        self.theme_group = QButtonGroup(self)
        self.theme_group.addButton(self.light_radio)
        self.theme_group.addButton(self.dark_radio)
        self.light_radio.toggled.connect(self.on_theme_changed)
        theme_layout.addWidget(self.light_radio)
        theme_layout.addWidget(self.dark_radio)
        theme_layout.addStretch()
        appearance_layout.addLayout(theme_layout)

        appearance_group.setLayout(appearance_layout)
        main_layout.addWidget(appearance_group)

        # Группа "Поведение"
        behavior_group = QGroupBox("Поведение")
        behavior_layout = QVBoxLayout()

        self.auto_login_cb = QCheckBox("Автоматически входить при запуске")
        self.auto_login_cb.toggled.connect(lambda v: self.config.set("auto_login", v))
        behavior_layout.addWidget(self.auto_login_cb)

        self.minimize_to_tray_cb = QCheckBox("Сворачивать в трей вместо панели задач")
        self.minimize_to_tray_cb.toggled.connect(lambda v: self.config.set("minimize_to_tray", v))
        behavior_layout.addWidget(self.minimize_to_tray_cb)

        self.close_to_tray_cb = QCheckBox("Закрывать в трей вместо выхода")
        self.close_to_tray_cb.toggled.connect(lambda v: self.config.set("close_to_tray", v))
        behavior_layout.addWidget(self.close_to_tray_cb)

        self.check_updates_cb = QCheckBox("Проверять обновления при запуске")
        self.check_updates_cb.toggled.connect(lambda v: self.config.set("check_updates", v))
        behavior_layout.addWidget(self.check_updates_cb)

        behavior_group.setLayout(behavior_layout)
        main_layout.addWidget(behavior_group)

        # Группа "Производительность"
        perf_group = QGroupBox("Производительность")
        perf_layout = QVBoxLayout()

        cache_layout = QHBoxLayout()
        cache_layout.addWidget(QLabel("Время жизни кэша (сек):"))
        self.cache_spin = QSpinBox()
        self.cache_spin.setRange(60, 3600)
        self.cache_spin.setSingleStep(60)
        self.cache_spin.valueChanged.connect(lambda v: self.config.set("cache_ttl", v))
        cache_layout.addWidget(self.cache_spin)
        cache_layout.addStretch()
        perf_layout.addLayout(cache_layout)

        perf_group.setLayout(perf_layout)
        main_layout.addWidget(perf_group)

        # Разделитель
        separator = QLabel()
        separator.setFixedHeight(1)
        separator.setStyleSheet("background-color: gray;")
        main_layout.addWidget(separator)

        # Кнопка выхода
        self.logout_btn = AnimatedButton("Выйти из аккаунта", theme=self.theme)
        self.logout_btn.clicked.connect(self.logout)
        main_layout.addWidget(self.logout_btn)

        # Информация о версии
        version_label = QLabel(f"Версия приложения: {version.VERSION}")
        version_label.setAlignment(Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight)
        version_label.setStyleSheet("color: gray;")
        main_layout.addStretch()
        main_layout.addWidget(version_label)

    def apply_theme(self):
        colors = LIGHT_THEME if self.theme == "light" else DARK_THEME
        self.logout_btn.set_theme(self.theme)

    def set_theme(self, theme):
        self.theme = theme
        self.apply_theme()

    def load_settings(self):
        """Загружает значения из конфига в UI."""
        self.light_radio.setChecked(self.config.get("theme") == "light")
        self.dark_radio.setChecked(self.config.get("theme") == "dark")
        self.auto_login_cb.setChecked(self.config.get("auto_login", True))
        self.minimize_to_tray_cb.setChecked(self.config.get("minimize_to_tray", True))
        self.close_to_tray_cb.setChecked(self.config.get("close_to_tray", True))
        self.check_updates_cb.setChecked(self.config.get("check_updates", True))
        self.cache_spin.setValue(self.config.get("cache_ttl", 300))

    def on_theme_changed(self):
        if self.light_radio.isChecked():
            new_theme = "light"
        else:
            new_theme = "dark"
        self.theme_changed.emit(new_theme)

    @asyncSlot()
    async def logout(self):
        reply = QMessageBox.question(self, "Подтверждение", "Вы уверены, что хотите выйти из аккаунта?",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.logout_requested.emit()