from PyQt6.QtWidgets import QPushButton
from PyQt6.QtCore import QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt6.QtGui import QColor
from notebooklm_desktop.ui.resources import LIGHT_THEME, DARK_THEME

class AnimatedButton(QPushButton):
    """Кнопка с анимацией изменения цвета фона при наведении."""

    def __init__(self, text="", parent=None, theme="light"):
        super().__init__(text, parent)
        self.theme = theme
        self._color = LIGHT_THEME["accent"] if theme == "light" else DARK_THEME["accent"]
        self._hover_color = LIGHT_THEME["accent_hover"] if theme == "light" else DARK_THEME["accent_hover"]
        self._animation = QPropertyAnimation(self, b"color", self)
        self._animation.setDuration(200)
        self._animation.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {self._color.name()};
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }}
        """)

    def get_color(self):
        return self._color

    def set_color(self, color):
        self._color = color
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {self._color.name()};
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }}
        """)

    color = pyqtProperty(QColor, get_color, set_color)

    def enterEvent(self, event):
        self._animation.stop()
        self._animation.setEndValue(self._hover_color)
        self._animation.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._animation.stop()
        self._animation.setEndValue(self._color)
        self._animation.start()
        super().leaveEvent(event)

    def set_theme(self, theme):
        self.theme = theme
        if theme == "light":
            self._color = LIGHT_THEME["accent"]
            self._hover_color = LIGHT_THEME["accent_hover"]
        else:
            self._color = DARK_THEME["accent"]
            self._hover_color = DARK_THEME["accent_hover"]
        self.set_color(self._color)