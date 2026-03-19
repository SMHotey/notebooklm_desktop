# ui/notebooks_page.py
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
                             QPushButton, QLabel, QInputDialog, QMessageBox, QMenu, QProgressBar,
                             QFrame, QSplitter, QTextEdit)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QFont, QAction
from notebooklm_desktop.utils.logger import get_logger
from notebooklm_desktop.utils.async_helpers import asyncSlot
from notebooklm_desktop.ui.widgets.animated_button import AnimatedButton
from notebooklm_desktop.ui.resources import LIGHT_THEME, DARK_THEME

logger = get_logger(__name__)

class NotebooksPage(QWidget):
    """Страница со списком ноутбуков."""

    notebook_selected = pyqtSignal(str, str)  # ID, название
    notebook_selected_for_chat = pyqtSignal(str, str)  # ID, название

    def __init__(self, wrapper, db, config, theme="light"):
        super().__init__()
        self.wrapper = wrapper
        self.db = db
        self.config = config
        self.theme = theme
        self.notebooks = []  # список объектов Notebook
        self.current_notebook_id = None

        self.setup_ui()
        self.apply_theme()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # Заголовок
        title = QLabel("Мои ноутбуки")
        title_font = QFont("Segoe UI", 18, QFont.Weight.Bold)
        title.setFont(title_font)
        main_layout.addWidget(title)

        # Кнопка создания ноутбука и поиск
        top_layout = QHBoxLayout()
        self.create_btn = AnimatedButton("Создать ноутбук", theme=self.theme)
        self.create_btn.clicked.connect(self.create_notebook)
        top_layout.addWidget(self.create_btn)

        self.search_edit = QTextEdit()
        self.search_edit.setPlaceholderText("Поиск ноутбуков...")
        self.search_edit.setMaximumHeight(30)
        self.search_edit.textChanged.connect(self.filter_notebooks)
        top_layout.addWidget(self.search_edit)

        main_layout.addLayout(top_layout)

        # Прогресс-бар
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        main_layout.addWidget(self.progress)

        # Сплиттер для списка и деталей
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Список ноутбуков
        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self.list_widget.itemClicked.connect(self.on_item_clicked)
        self.list_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self.show_context_menu)
        splitter.addWidget(self.list_widget)

        # Панель деталей
        self.details_widget = QFrame()
        details_layout = QVBoxLayout(self.details_widget)
        self.details_label = QLabel("Выберите ноутбук для просмотра деталей")
        self.details_label.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.details_label.setWordWrap(True)
        details_layout.addWidget(self.details_label)

        self.chat_btn = AnimatedButton("Перейти в чат", theme=self.theme)
        self.chat_btn.clicked.connect(self.open_chat)
        self.chat_btn.setEnabled(False)
        details_layout.addWidget(self.chat_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        splitter.addWidget(self.details_widget)
        splitter.setSizes([300, 400])

        main_layout.addWidget(splitter)

    def apply_theme(self):
        colors = LIGHT_THEME if self.theme == "light" else DARK_THEME
        self.list_widget.setStyleSheet(f"""
            QListWidget {{
                background-color: {colors['bg_secondary'].name()};
                border: 1px solid {colors['border'].name()};
                border-radius: 4px;
                outline: none;
            }}
            QListWidget::item {{
                padding: 8px;
                border-bottom: 1px solid {colors['border'].name()};
            }}
            QListWidget::item:selected {{
                background-color: {colors['accent'].name()};
                color: white;
            }}
        """)
        self.details_widget.setStyleSheet(f"""
            QFrame {{
                background-color: {colors['bg_secondary'].name()};
                border: 1px solid {colors['border'].name()};
                border-radius: 4px;
                padding: 10px;
            }}
        """)
        self.search_edit.setStyleSheet(f"""
            QTextEdit {{
                background-color: {colors['bg_primary'].name()};
                border: 1px solid {colors['border'].name()};
                border-radius: 4px;
                padding: 4px;
                color: {colors['text_primary'].name()};
            }}
        """)
        self.create_btn.set_theme(self.theme)
        self.chat_btn.set_theme(self.theme)

    def set_theme(self, theme):
        self.theme = theme
        self.apply_theme()

    def filter_notebooks(self):
        filter_text = self.search_edit.toPlainText().strip().lower()
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            item.setHidden(filter_text not in item.text().lower())

    @asyncSlot()
    async def load_notebooks(self, force_refresh: bool = False):
        """Загружает список ноутбуков и отображает их."""
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)  # бесконечная анимация
        self.list_widget.clear()
        try:
            self.notebooks = await self.wrapper.get_notebooks(force_refresh=force_refresh)
            for nb in self.notebooks:
                sources_count = len(nb.sources) if hasattr(nb, 'sources') else '?'
                item_text = f"{nb.title} (📚 {sources_count})"
                item = QListWidgetItem(item_text)
                item.setData(Qt.ItemDataRole.UserRole, nb.id)
                self.list_widget.addItem(item)

                # Обновляем кэш в БД
                self.db.update_notebook_cache(nb.id, nb.title,
                                              sources_count if isinstance(sources_count, int) else 0)

            logger.info(f"Загружено {len(self.notebooks)} ноутбуков")
        except Exception as e:
            logger.exception("Ошибка загрузки ноутбуков")
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить ноутбуки: {str(e)}")
        finally:
            self.progress.setVisible(False)

    def on_item_clicked(self, item):
        notebook_id = item.data(Qt.ItemDataRole.UserRole)
        self.current_notebook_id = notebook_id
        notebook = next((nb for nb in self.notebooks if nb.id == notebook_id), None)
        if notebook:
            sources_count = len(notebook.sources) if hasattr(notebook, 'sources') else '?'
            self.details_label.setText(
                f"<b>Название:</b> {notebook.title}<br>"
                f"<b>ID:</b> {notebook.id}<br>"
                f"<b>Источников:</b> {sources_count}"
            )
            self.chat_btn.setEnabled(True)
            self.notebook_selected.emit(notebook_id, notebook.title)

    @asyncSlot()
    async def create_notebook(self):
        title, ok = QInputDialog.getText(self, "Создание ноутбука", "Введите название:")
        if not ok or not title.strip():
            return
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)
        try:
            new_nb = await self.wrapper.create_notebook(title.strip())
            logger.info(f"Ноутбук создан: {new_nb.id}")
            # Обновляем БД
            self.db.update_notebook_cache(new_nb.id, new_nb.title, 0)
            await self.load_notebooks(force_refresh=True)
        except Exception as e:
            logger.exception("Ошибка создания ноутбука")
            QMessageBox.critical(self, "Ошибка", f"Не удалось создать ноутбук: {str(e)}")
        finally:
            self.progress.setVisible(False)

    def show_context_menu(self, pos):
        item = self.list_widget.itemAt(pos)
        if not item:
            return
        notebook_id = item.data(Qt.ItemDataRole.UserRole)
        notebook = next((nb for nb in self.notebooks if nb.id == notebook_id), None)
        if not notebook:
            return

        menu = QMenu()
        open_action = QAction("Открыть в чате", self)
        open_action.triggered.connect(lambda: self.open_chat_with_notebook(notebook_id, notebook.title))
        menu.addAction(open_action)

        rename_action = QAction("Переименовать", self)
        rename_action.triggered.connect(lambda: self.rename_notebook(notebook))
        menu.addAction(rename_action)

        delete_action = QAction("Удалить", self)
        delete_action.triggered.connect(lambda: self.delete_notebook(notebook_id))
        menu.addAction(delete_action)

        menu.exec(self.list_widget.mapToGlobal(pos))

    def open_chat_with_notebook(self, notebook_id, notebook_title):
        self.notebook_selected_for_chat.emit(notebook_id, notebook_title)

    def open_chat(self):
        if self.current_notebook_id:
            notebook = next((nb for nb in self.notebooks if nb.id == self.current_notebook_id), None)
            title = notebook.title if notebook else ""
            self.notebook_selected_for_chat.emit(self.current_notebook_id, title)

    @asyncSlot()
    async def rename_notebook(self, notebook):
        new_title, ok = QInputDialog.getText(self, "Переименование", "Новое название:", text=notebook.title)
        if not ok or not new_title.strip() or new_title == notebook.title:
            return
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)
        try:
            await self.wrapper.rename_notebook(notebook.id, new_title.strip())
            # Обновляем БД
            self.db.update_notebook_cache(notebook.id, new_title.strip(), len(notebook.sources) if hasattr(notebook, 'sources') else 0)
            await self.load_notebooks(force_refresh=True)
        except NotImplementedError:
            QMessageBox.information(self, "Информация", "Переименование временно не поддерживается библиотекой.")
        except Exception as e:
            logger.exception("Ошибка переименования")
            QMessageBox.critical(self, "Ошибка", f"Не удалось переименовать: {str(e)}")
        finally:
            self.progress.setVisible(False)

    @asyncSlot()
    async def delete_notebook(self, notebook_id):
        reply = QMessageBox.question(self, "Подтверждение", "Вы уверены, что хотите удалить этот ноутбук?",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)
        try:
            await self.wrapper.delete_notebook(notebook_id)
            # Помечаем как удалённый в БД
            self.db.mark_notebook_deleted(notebook_id)
            await self.load_notebooks(force_refresh=True)
            if self.current_notebook_id == notebook_id:
                self.current_notebook_id = None
                self.details_label.setText("Выберите ноутбук для просмотра деталей")
                self.chat_btn.setEnabled(False)
        except Exception as e:
            logger.exception("Ошибка удаления")
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить: {str(e)}")
        finally:
            self.progress.setVisible(False)

    def show_info(self, message):
        QMessageBox.information(self, "Информация", message)