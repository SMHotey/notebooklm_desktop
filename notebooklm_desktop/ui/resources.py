from PyQt6.QtGui import QPalette, QColor, QLinearGradient, QBrush
from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, pyqtProperty

# Цвета для светлой темы
LIGHT_THEME = {
    "bg_primary": QColor(255, 255, 255),
    "bg_secondary": QColor(245, 245, 245),
    "text_primary": QColor(33, 33, 33),
    "text_secondary": QColor(117, 117, 117),
    "accent": QColor(33, 150, 243),
    "accent_hover": QColor(25, 118, 210),
    "border": QColor(224, 224, 224),
    "success": QColor(76, 175, 80),
    "error": QColor(244, 67, 54),
    "warning": QColor(255, 152, 0),
}

# Цвета для тёмной темы
DARK_THEME = {
    "bg_primary": QColor(33, 33, 33),
    "bg_secondary": QColor(66, 66, 66),
    "text_primary": QColor(255, 255, 255),
    "text_secondary": QColor(158, 158, 158),
    "accent": QColor(33, 150, 243),
    "accent_hover": QColor(100, 181, 246),
    "border": QColor(97, 97, 97),
    "success": QColor(76, 175, 80),
    "error": QColor(244, 67, 54),
    "warning": QColor(255, 152, 0),
}

# Градиенты для фонов
def get_primary_gradient(theme_colors):
    grad = QLinearGradient(0, 0, 0, 1)
    grad.setCoordinateMode(QLinearGradient.CoordinateMode.ObjectBoundingMode)
    grad.setColorAt(0, theme_colors["bg_primary"])
    grad.setColorAt(1, theme_colors["bg_secondary"])
    return grad

# Анимации
class FadeAnimation(QPropertyAnimation):
    def __init__(self, target, property=b"opacity", parent=None):
        super().__init__(target, property, parent)
        self.setDuration(300)
        self.setEasingCurve(QEasingCurve.Type.InOutQuad)

class SlideAnimation(QPropertyAnimation):
    def __init__(self, target, property=b"pos", parent=None):
        super().__init__(target, property, parent)
        self.setDuration(400)
        self.setEasingCurve(QEasingCurve.Type.OutCubic)

# Стили для виджетов (QSS)
def get_style_sheet(theme):
    colors = DARK_THEME if theme == "dark" else LIGHT_THEME
    return f"""
    QWidget {{
        background-color: {colors['bg_primary'].name()};
        color: {colors['text_primary'].name()};
        font-family: 'Segoe UI', 'Arial', sans-serif;
        font-size: 12pt;
    }}
    QPushButton {{
        background-color: {colors['accent'].name()};
        color: white;
        border: none;
        padding: 8px 16px;
        border-radius: 4px;
        font-weight: bold;
    }}
    QPushButton:hover {{
        background-color: {colors['accent_hover'].name()};
    }}
    QPushButton:pressed {{
        background-color: {colors['accent'].name()};
        padding-top: 9px;
        padding-bottom: 7px;
    }}
    QPushButton:disabled {{
        background-color: {colors['bg_secondary'].name()};
        color: {colors['text_secondary'].name()};
    }}
    QLineEdit, QTextEdit, QPlainTextEdit {{
        background-color: {colors['bg_secondary'].name()};
        border: 1px solid {colors['border'].name()};
        border-radius: 4px;
        padding: 4px;
        selection-background-color: {colors['accent'].name()};
    }}
    QListWidget, QTreeWidget {{
        background-color: {colors['bg_primary'].name()};
        border: 1px solid {colors['border'].name()};
        outline: none;
    }}
    QListWidget::item:selected, QTreeWidget::item:selected {{
        background-color: {colors['accent'].name()};
        color: white;
    }}
    QScrollBar:vertical {{
        background-color: {colors['bg_secondary'].name()};
        width: 12px;
        border-radius: 6px;
    }}
    QScrollBar::handle:vertical {{
        background-color: {colors['border'].name()};
        min-height: 20px;
        border-radius: 6px;
    }}
    QScrollBar::handle:vertical:hover {{
        background-color: {colors['accent'].name()};
    }}
    """