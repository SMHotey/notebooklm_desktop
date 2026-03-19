from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QLinearGradient, QBrush
from PyQt6.QtCore import QRectF

class GradientWidget(QWidget):
    """Виджет с градиентным фоном."""

    def __init__(self, parent=None, color_start=None, color_end=None):
        super().__init__(parent)
        self.color_start = color_start
        self.color_end = color_end

    def paintEvent(self, event):
        if self.color_start is None or self.color_end is None:
            return
        painter = QPainter(self)
        rect = QRectF(self.rect())
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0, self.color_start)
        gradient.setColorAt(1, self.color_end)
        painter.fillRect(rect, gradient)