# ui/widgets/tab_widget.py
from PyQt6.QtWidgets import QTabWidget, QWidget, QTabBar, QMenu
from PyQt6.QtCore import Qt, pyqtSignal, QPoint
from PyQt6.QtGui import QAction
from notebooklm_desktop.ui.resources import LIGHT_THEME, DARK_THEME


class CloseableTabBar(QTabBar):
    """Таббар с кнопками закрытия на вкладках."""

    tab_close_requested = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTabsClosable(True)
        self.tabCloseRequested.connect(self.tab_close_requested)

    def mousePressEvent(self, event):
        """Обработка среднего клика для закрытия вкладки."""
        if event.button() == Qt.MouseButton.MiddleButton:
            tab = self.tabAt(event.pos())
            if tab >= 0:
                self.tab_close_requested.emit(tab)
        super().mousePressEvent(event)


class ChatTabWidget(QTabWidget):
    """Виджет вкладок для чатов с дополнительными возможностями."""

    tab_changed = pyqtSignal(int)  # индекс новой активной вкладки
    tab_renamed = pyqtSignal(int, str)  # индекс, новое название

    def __init__(self, parent=None, theme="light"):
        super().__init__(parent)
        self.theme = theme
        self.setTabBar(CloseableTabBar(self))
        self.setMovable(True)
        self.setTabsClosable(True)

        # Настройки контекстного меню
        self.tabBar().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabBar().customContextMenuRequested.connect(self.show_context_menu)

        self.tabCloseRequested.connect(self.close_tab)
        self.currentChanged.connect(self.tab_changed.emit)

        self.apply_theme()

    def apply_theme(self):
        """Применяет стили в зависимости от темы."""
        colors = LIGHT_THEME if self.theme == "light" else DARK_THEME

        self.setStyleSheet(f"""
            QTabWidget::pane {{
                border: 1px solid {colors['border'].name()};
                background-color: {colors['bg_primary'].name()};
                border-radius: 4px;
            }}
            QTabBar::tab {{
                background-color: {colors['bg_secondary'].name()};
                color: {colors['text_primary'].name()};
                border: 1px solid {colors['border'].name()};
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                padding: 8px 12px;
                margin-right: 2px;
            }}
            QTabBar::tab:selected {{
                background-color: {colors['bg_primary'].name()};
                border-bottom: 2px solid {colors['accent'].name()};
            }}
            QTabBar::tab:hover {{
                background-color: {colors['accent'].name()};
                color: white;
            }}
            QTabBar::close-button {{
                image: url(none);  /* Будем использовать иконку из кода */
                subcontrol-position: right;
                padding: 2px;
            }}
            QTabBar::close-button:hover {{
                background-color: {colors['error'].name()};
                border-radius: 2px;
            }}
        """)

    def set_theme(self, theme):
        self.theme = theme
        self.apply_theme()

    def add_chat_tab(self, widget: QWidget, title: str, chat_id: int = None):
        """Добавляет новую вкладку чата."""
        index = self.addTab(widget, title)
        if chat_id is not None:
            widget.chat_session_id = chat_id  # Сохраняем ID сессии в виджете
        return index

    def close_tab(self, index: int):
        """Закрывает вкладку."""
        widget = self.widget(index)
        if widget:
            widget.deleteLater()
        self.removeTab(index)

    def show_context_menu(self, pos: QPoint):
        """Показывает контекстное меню для вкладки."""
        tab_index = self.tabBar().tabAt(pos)
        if tab_index < 0:
            return

        menu = QMenu()

        rename_action = QAction("Переименовать", self)
        rename_action.triggered.connect(lambda: self.rename_tab(tab_index))
        menu.addAction(rename_action)

        duplicate_action = QAction("Дублировать чат", self)
        duplicate_action.triggered.connect(lambda: self.duplicate_tab(tab_index))
        menu.addAction(duplicate_action)

        menu.addSeparator()

        close_action = QAction("Закрыть", self)
        close_action.triggered.connect(lambda: self.close_tab(tab_index))
        menu.addAction(close_action)

        close_others_action = QAction("Закрыть другие", self)
        close_others_action.triggered.connect(lambda: self.close_other_tabs(tab_index))
        menu.addAction(close_others_action)

        menu.exec(self.tabBar().mapToGlobal(pos))

    def rename_tab(self, index: int):
        """Переименовывает вкладку."""
        from PyQt6.QtWidgets import QInputDialog

        current_title = self.tabText(index)
        new_title, ok = QInputDialog.getText(
            self, "Переименовать чат",
            "Введите новое название:",
            text=current_title
        )

        if ok and new_title.strip():
            self.setTabText(index, new_title.strip())
            self.tab_renamed.emit(index, new_title.strip())

    def duplicate_tab(self, index: int):
        """Дублирует вкладку с тем же чатом."""
        # Будет реализовано позже через копирование истории
        pass

    def close_other_tabs(self, keep_index: int):
        """Закрывает все вкладки, кроме указанной."""
        for i in range(self.count() - 1, -1, -1):
            if i != keep_index:
                self.close_tab(i)