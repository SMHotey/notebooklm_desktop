# notebooklm_desktop/ui/chat_page.py
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
                             QPushButton, QLabel, QFrame, QMessageBox,
                             QFileDialog, QComboBox, QListWidget, QListWidgetItem)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
import json
import datetime

from notebooklm_desktop.utils.logger import get_logger
from notebooklm_desktop.utils.async_helpers import asyncSlot
from notebooklm_desktop.ui.widgets.animated_button import AnimatedButton
from notebooklm_desktop.ui.widgets.tab_widget import ChatTabWidget
from notebooklm_desktop.ui.resources import LIGHT_THEME, DARK_THEME

logger = get_logger(__name__)


class ChatWidget(QWidget):
    """Виджет отдельного чата (одна вкладка)."""

    message_sent = pyqtSignal(str, str)  # (role, content)

    def __init__(self, wrapper, db, notebook_id: str, chat_session_id: int = None, theme="light"):
        super().__init__()
        self.wrapper = wrapper
        self.db = db
        self.notebook_id = notebook_id
        self.chat_session_id = chat_session_id
        self.theme = theme
        self.messages = []  # Текущие сообщения в UI

        self.setup_ui()
        self.apply_theme()

        if chat_session_id:
            self.load_messages()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # Область сообщений
        self.messages_widget = QListWidget()
        self.messages_widget.setWordWrap(True)
        self.messages_widget.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        layout.addWidget(self.messages_widget)

        # Индикатор "печатает"
        self.typing_label = QLabel("Ассистент печатает...")
        self.typing_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.typing_label.hide()
        layout.addWidget(self.typing_label)

        # Панель ввода
        input_layout = QHBoxLayout()

        self.input_edit = QTextEdit()
        self.input_edit.setPlaceholderText("Введите сообщение... (Ctrl+Enter для отправки)")
        self.input_edit.setMaximumHeight(100)
        input_layout.addWidget(self.input_edit)

        self.send_btn = AnimatedButton("Отправить", theme=self.theme)
        self.send_btn.clicked.connect(self.send_message)
        input_layout.addWidget(self.send_btn)

        layout.addLayout(input_layout)

    def apply_theme(self):
        colors = LIGHT_THEME if self.theme == "light" else DARK_THEME

        self.messages_widget.setStyleSheet(f"""
            QListWidget {{
                background-color: {colors['bg_secondary'].name()};
                border: 1px solid {colors['border'].name()};
                border-radius: 4px;
            }}
            QListWidget::item {{
                border: none;
                padding: 5px;
                margin: 5px;
            }}
        """)

        self.input_edit.setStyleSheet(f"""
            QTextEdit {{
                background-color: {colors['bg_primary'].name()};
                border: 1px solid {colors['border'].name()};
                border-radius: 4px;
                padding: 8px;
                color: {colors['text_primary'].name()};
            }}
        """)

        self.send_btn.set_theme(self.theme)

    def set_theme(self, theme):
        self.theme = theme
        self.apply_theme()

    def load_messages(self):
        """Загружает сообщения из БД."""
        self.messages_widget.clear()
        messages = self.db.get_messages(self.chat_session_id)

        for msg in messages:
            self.add_message_to_ui(msg.role, msg.content,
                                   json.loads(msg.sources) if msg.sources else None)

    def add_message_to_ui(self, role: str, content: str, sources: list = None):
        """Добавляет сообщение в интерфейс."""
        from PyQt6.QtWidgets import QListWidgetItem

        item = QListWidgetItem()
        widget = QFrame()
        layout = QVBoxLayout(widget)

        colors = LIGHT_THEME if self.theme == "light" else DARK_THEME

        if role == "user":
            bg_color = colors["accent"]
            text_color = "white"
            alignment = Qt.AlignmentFlag.AlignRight
        else:
            bg_color = colors["bg_primary"]
            text_color = colors["text_primary"]
            alignment = Qt.AlignmentFlag.AlignLeft

        # Контейнер для сообщения
        msg_container = QFrame()
        msg_container.setStyleSheet(f"""
            QFrame {{
                background-color: {bg_color.name()};
                border-radius: 10px;
                padding: 10px;
                max-width: 80%;
            }}
        """)
        msg_layout = QVBoxLayout(msg_container)

        # Текст сообщения
        label = QLabel(content)
        label.setWordWrap(True)
        label.setStyleSheet(f"color: {text_color}; font-size: 12pt; background: transparent;")
        label.setTextFormat(Qt.TextFormat.RichText)  # Поддержка форматирования
        msg_layout.addWidget(label)

        # Источники
        if sources:
            sources_text = "📚 Источники: " + ", ".join([s.get('title', str(s)) for s in sources])
            sources_label = QLabel(sources_text)
            sources_label.setWordWrap(True)
            sources_label.setStyleSheet(f"""
                color: {colors['text_secondary'].name()}; 
                font-size: 9pt; 
                margin-top: 5px;
                background: transparent;
            """)
            msg_layout.addWidget(sources_label)

        # Время
        time_label = QLabel(datetime.datetime.now().strftime("%H:%M"))
        time_label.setStyleSheet(f"color: {colors['text_secondary'].name()}; font-size: 8pt; background: transparent;")
        time_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        msg_layout.addWidget(time_label)

        # Добавляем контейнер в основной layout с выравниванием
        container_layout = QHBoxLayout()
        if role == "user":
            container_layout.addStretch()
            container_layout.addWidget(msg_container)
        else:
            container_layout.addWidget(msg_container)
            container_layout.addStretch()

        layout.addLayout(container_layout)
        widget.setLayout(layout)

        item.setSizeHint(widget.sizeHint())
        self.messages_widget.addItem(item)
        self.messages_widget.setItemWidget(item, widget)

        # Прокрутка вниз
        self.messages_widget.scrollToBottom()

    @asyncSlot()
    async def send_message(self):
        """Отправляет сообщение."""
        text = self.input_edit.toPlainText().strip()
        if not text:
            return

        # Добавляем сообщение пользователя
        self.add_message_to_ui("user", text)
        self.input_edit.clear()
        self.send_btn.setEnabled(False)
        self.typing_label.show()

        # Сохраняем в БД
        if self.chat_session_id:
            self.db.add_message(self.chat_session_id, "user", text)

        try:
            # Отправляем запрос
            result = await self.wrapper.ask(self.notebook_id, text)

            answer = result.answer
            sources = result.sources if hasattr(result, 'sources') else []

            # Добавляем ответ
            self.add_message_to_ui("assistant", answer, sources)

            # Сохраняем в БД
            if self.chat_session_id:
                self.db.add_message(self.chat_session_id, "assistant", answer, sources)

            self.message_sent.emit("assistant", answer)

        except Exception as e:
            logger.exception("Ошибка при отправке сообщения")
            QMessageBox.critical(self, "Ошибка", f"Не удалось получить ответ: {str(e)}")

        finally:
            self.send_btn.setEnabled(True)
            self.typing_label.hide()

    def clear_chat(self):
        """Очищает текущий чат (только UI, БД не трогаем)."""
        self.messages_widget.clear()

    def export_chat(self, file_path: str):
        """Экспортирует чат в файл."""
        messages = self.db.get_messages(self.chat_session_id) if self.chat_session_id else []

        if file_path.endswith('.json'):
            data = [msg.to_dict() for msg in messages]
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        else:
            with open(file_path, 'w', encoding='utf-8') as f:
                for msg in messages:
                    role = "Пользователь" if msg.role == "user" else "Ассистент"
                    f.write(f"{role} ({msg.timestamp.strftime('%H:%M')}):\n")
                    f.write(f"{msg.content}\n")
                    if msg.sources:
                        sources = json.loads(msg.sources)
                        if sources:
                            f.write(f"Источники: {sources}\n")
                    f.write("\n")


class ChatPage(QWidget):
    """Страница чата с поддержкой нескольких вкладок."""

    back_to_notebooks = pyqtSignal()

    def __init__(self, wrapper, db, theme="light"):
        super().__init__()
        self.wrapper = wrapper
        self.db = db
        self.theme = theme
        self.current_notebook_id = None
        self.current_notebook_title = ""

        self.setup_ui()
        self.apply_theme()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # Верхняя панель
        top_layout = QHBoxLayout()

        self.back_btn = AnimatedButton("← Назад к ноутбукам", theme=self.theme)
        self.back_btn.clicked.connect(self.back_to_notebooks.emit)
        top_layout.addWidget(self.back_btn)

        self.notebook_label = QLabel("Ноутбук не выбран")
        self.notebook_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        notebook_font = QFont("Segoe UI", 14, QFont.Weight.Bold)
        self.notebook_label.setFont(notebook_font)
        top_layout.addWidget(self.notebook_label)

        # Селектор чатов
        self.chat_selector = QComboBox()
        self.chat_selector.setMinimumWidth(200)
        self.chat_selector.currentIndexChanged.connect(self.switch_chat)
        top_layout.addWidget(self.chat_selector)

        self.new_chat_btn = AnimatedButton("+ Новый чат", theme=self.theme)
        self.new_chat_btn.clicked.connect(self.create_new_chat)
        top_layout.addWidget(self.new_chat_btn)

        self.export_btn = AnimatedButton("📥 Экспорт", theme=self.theme)
        self.export_btn.clicked.connect(self.export_current_chat)
        top_layout.addWidget(self.export_btn)

        main_layout.addLayout(top_layout)

        # Виджет вкладок
        self.tab_widget = ChatTabWidget(self, self.theme)
        self.tab_widget.tab_changed.connect(self.on_tab_changed)
        self.tab_widget.tab_renamed.connect(self.on_tab_renamed)
        main_layout.addWidget(self.tab_widget)

    def apply_theme(self):
        colors = LIGHT_THEME if self.theme == "light" else DARK_THEME

        self.notebook_label.setStyleSheet(f"color: {colors['text_primary'].name()};")

        self.chat_selector.setStyleSheet(f"""
            QComboBox {{
                background-color: {colors['bg_secondary'].name()};
                color: {colors['text_primary'].name()};
                border: 1px solid {colors['border'].name()};
                border-radius: 4px;
                padding: 5px;
            }}
            QComboBox::drop-down {{
                border: none;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: 5px solid {colors['text_secondary'].name()};
                border-top: 5px solid transparent;
                border-bottom: 5px solid transparent;
            }}
        """)

        self.back_btn.set_theme(self.theme)
        self.new_chat_btn.set_theme(self.theme)
        self.export_btn.set_theme(self.theme)
        self.tab_widget.set_theme(self.theme)

    def set_theme(self, theme):
        self.theme = theme
        self.apply_theme()

    def set_notebook(self, notebook_id: str, notebook_title: str = ""):
        """Устанавливает текущий ноутбук и загружает его чаты."""
        self.current_notebook_id = notebook_id
        self.current_notebook_title = notebook_title or notebook_id[:8]
        self.notebook_label.setText(f"Чат с: {self.current_notebook_title}")

        # Загружаем существующие сессии чатов
        self.load_chat_sessions()

    def load_chat_sessions(self):
        """Загружает все сессии чатов для текущего ноутбука."""
        self.chat_selector.clear()

        # Удаляем все текущие вкладки
        while self.tab_widget.count() > 0:
            self.tab_widget.close_tab(0)

        if not self.current_notebook_id:
            return

        sessions = self.db.get_chat_sessions(self.current_notebook_id)

        if not sessions:
            # Создаём новый чат по умолчанию
            self.create_new_chat()
        else:
            for session in sessions:
                self.chat_selector.addItem(session.title or f"Чат от {session.created_at.strftime('%d.%m.%Y')}",
                                           session.id)

                # Создаём вкладку
                chat_widget = ChatWidget(
                    self.wrapper, self.db,
                    self.current_notebook_id, session.id,
                    self.theme
                )
                self.tab_widget.add_chat_tab(chat_widget, session.title or f"Чат {len(sessions)}", session.id)

    def create_new_chat(self):
        """Создаёт новый чат."""
        if not self.current_notebook_id:
            return

        # Создаём в БД
        session_id = self.db.create_chat_session(
            self.current_notebook_id,
            f"Чат {datetime.datetime.now().strftime('%d.%m.%Y %H:%M')}"
        )

        # Добавляем в селектор
        title = f"Чат {datetime.datetime.now().strftime('%d.%m.%Y %H:%M')}"
        self.chat_selector.addItem(title, session_id)
        self.chat_selector.setCurrentIndex(self.chat_selector.count() - 1)

        # Создаём вкладку
        chat_widget = ChatWidget(
            self.wrapper, self.db,
            self.current_notebook_id, session_id,
            self.theme
        )
        index = self.tab_widget.add_chat_tab(chat_widget, title, session_id)
        self.tab_widget.setCurrentIndex(index)

    def switch_chat(self, index: int):
        """Переключает чат по выбору в комбобоксе."""
        if index < 0:
            return

        session_id = self.chat_selector.currentData()

        # Ищем вкладку с таким session_id
        for i in range(self.tab_widget.count()):
            widget = self.tab_widget.widget(i)
            if hasattr(widget, 'chat_session_id') and widget.chat_session_id == session_id:
                self.tab_widget.setCurrentIndex(i)
                break

    def on_tab_changed(self, index: int):
        """Обрабатывает смену активной вкладки."""
        widget = self.tab_widget.widget(index)
        if widget and hasattr(widget, 'chat_session_id'):
            # Обновляем селектор
            for i in range(self.chat_selector.count()):
                if self.chat_selector.itemData(i) == widget.chat_session_id:
                    self.chat_selector.setCurrentIndex(i)
                    break

    def on_tab_renamed(self, index: int, new_title: str):
        """Обрабатывает переименование вкладки."""
        widget = self.tab_widget.widget(index)
        if widget and hasattr(widget, 'chat_session_id'):
            # Обновляем в селекторе
            for i in range(self.chat_selector.count()):
                if self.chat_selector.itemData(i) == widget.chat_session_id:
                    self.chat_selector.setItemText(i, new_title)
                    break

    def export_current_chat(self):
        """Экспортирует текущий чат."""
        current_widget = self.tab_widget.currentWidget()
        if not current_widget or not hasattr(current_widget, 'chat_session_id'):
            QMessageBox.information(self, "Экспорт", "Нет активного чата для экспорта.")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить чат", "",
            "JSON Files (*.json);;Text Files (*.txt);;Markdown Files (*.md)"
        )

        if file_path:
            current_widget.export_chat(file_path)
            QMessageBox.information(self, "Экспорт", "Чат успешно экспортирован.")

    def clear_current_chat(self):
        """Очищает текущий чат."""
        current_widget = self.tab_widget.currentWidget()
        if current_widget:
            current_widget.clear_chat()