# core/database.py
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, ForeignKey, JSON, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session
from sqlalchemy.pool import QueuePool
from datetime import datetime
from pathlib import Path
import json
from typing import Optional, List, Dict, Any
from notebooklm_desktop.utils.logger import get_logger

logger = get_logger(__name__)

Base = declarative_base()


class NotebookCache(Base):
    """Кэш ноутбуков."""
    __tablename__ = 'notebook_cache'

    id = Column(String, primary_key=True)
    title = Column(String, nullable=False)
    sources_count = Column(Integer, default=0)
    last_sync = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_deleted = Column(Boolean, default=False)

    # Связи
    chat_sessions = relationship("ChatSession", back_populates="notebook", cascade="all, delete-orphan")

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'title': self.title,
            'sources_count': self.sources_count,
            'last_sync': self.last_sync.isoformat() if self.last_sync else None
        }


class ChatSession(Base):
    """Сессия чата с ноутбуком."""
    __tablename__ = 'chat_sessions'

    id = Column(Integer, primary_key=True)
    notebook_id = Column(String, ForeignKey('notebook_cache.id', ondelete='CASCADE'))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    title = Column(String, default="Новый чат")  # Можно задавать название чата

    # Связи
    notebook = relationship("NotebookCache", back_populates="chat_sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan",
                            order_by="ChatMessage.timestamp")

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'notebook_id': self.notebook_id,
            'title': self.title,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'messages': [msg.to_dict() for msg in self.messages]
        }


class ChatMessage(Base):
    """Сообщение в чате."""
    __tablename__ = 'chat_messages'

    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey('chat_sessions.id', ondelete='CASCADE'))
    role = Column(String, nullable=False)  # 'user' или 'assistant'
    content = Column(Text, nullable=False)
    sources = Column(JSON, nullable=True)  # Сохраняем источники как JSON
    timestamp = Column(DateTime, default=datetime.utcnow)

    # Связи
    session = relationship("ChatSession", back_populates="messages")

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'role': self.role,
            'content': self.content,
            'sources': json.loads(self.sources) if self.sources else [],
            'timestamp': self.timestamp.isoformat()
        }


class Database:
    """Менеджер базы данных."""

    def __init__(self, db_path: Optional[Path] = None):
        if db_path is None:
            db_path = Path.home() / ".notebooklm" / "data.db"

        db_path.parent.mkdir(parents=True, exist_ok=True)

        # Создаём движок с пулом соединений
        self.engine = create_engine(
            f"sqlite:///{db_path}",
            poolclass=QueuePool,
            pool_size=5,
            max_overflow=10,
            connect_args={"check_same_thread": False}  # Важно для многопоточности
        )

        # Создаём таблицы
        Base.metadata.create_all(self.engine)

        # Фабрика сессий
        self.SessionLocal = sessionmaker(bind=self.engine)

        logger.info(f"База данных инициализирована: {db_path}")

    def get_session(self) -> Session:
        """Возвращает новую сессию БД."""
        return self.SessionLocal()

    # Методы для работы с ноутбуками
    def update_notebook_cache(self, notebook_id: str, title: str, sources_count: int = 0):
        """Обновляет или создаёт запись о ноутбуке в кэше."""
        session = self.get_session()
        try:
            notebook = session.query(NotebookCache).filter_by(id=notebook_id).first()
            if notebook:
                notebook.title = title
                notebook.sources_count = sources_count
                notebook.last_sync = datetime.utcnow()
                notebook.is_deleted = False
            else:
                notebook = NotebookCache(
                    id=notebook_id,
                    title=title,
                    sources_count=sources_count,
                    last_sync=datetime.utcnow()
                )
                session.add(notebook)
            session.commit()
            logger.debug(f"Кэш ноутбука обновлён: {notebook_id}")
        except Exception as e:
            session.rollback()
            logger.exception(f"Ошибка обновления кэша ноутбука: {e}")
            raise
        finally:
            session.close()

    def mark_notebook_deleted(self, notebook_id: str):
        """Помечает ноутбук как удалённый (мягкое удаление)."""
        session = self.get_session()
        try:
            notebook = session.query(NotebookCache).filter_by(id=notebook_id).first()
            if notebook:
                notebook.is_deleted = True
                session.commit()
                logger.debug(f"Ноутбук помечен как удалённый: {notebook_id}")
        except Exception as e:
            session.rollback()
            logger.exception(f"Ошибка пометки удаления: {e}")
            raise
        finally:
            session.close()

    # Методы для работы с чатами
    def create_chat_session(self, notebook_id: str, title: str = "Новый чат") -> int:
        """Создаёт новую сессию чата."""
        session = self.get_session()
        try:
            chat_session = ChatSession(notebook_id=notebook_id, title=title)
            session.add(chat_session)
            session.commit()
            logger.debug(f"Создана сессия чата {chat_session.id} для ноутбука {notebook_id}")
            return chat_session.id
        except Exception as e:
            session.rollback()
            logger.exception(f"Ошибка создания сессии чата: {e}")
            raise
        finally:
            session.close()

    def get_chat_sessions(self, notebook_id: str) -> List[ChatSession]:
        """Возвращает все сессии чата для ноутбука."""
        session = self.get_session()
        try:
            sessions = session.query(ChatSession) \
                .filter_by(notebook_id=notebook_id) \
                .order_by(ChatSession.updated_at.desc()) \
                .all()
            return sessions
        finally:
            session.close()

    def add_message(self, session_id: int, role: str, content: str, sources: Optional[List] = None):
        """Добавляет сообщение в чат."""
        session = self.get_session()
        try:
            message = ChatMessage(
                session_id=session_id,
                role=role,
                content=content,
                sources=json.dumps(sources, ensure_ascii=False) if sources else None
            )
            session.add(message)

            # Обновляем время последнего изменения сессии
            chat_session = session.query(ChatSession).filter_by(id=session_id).first()
            if chat_session:
                chat_session.updated_at = datetime.utcnow()

            session.commit()
            logger.debug(f"Сообщение добавлено в сессию {session_id}")
        except Exception as e:
            session.rollback()
            logger.exception(f"Ошибка добавления сообщения: {e}")
            raise
        finally:
            session.close()

    def get_messages(self, session_id: int) -> List[ChatMessage]:
        """Возвращает все сообщения сессии."""
        session = self.get_session()
        try:
            messages = session.query(ChatMessage) \
                .filter_by(session_id=session_id) \
                .order_by(ChatMessage.timestamp) \
                .all()
            return messages
        finally:
            session.close()

    def delete_chat_session(self, session_id: int):
        """Удаляет сессию чата."""
        session = self.get_session()
        try:
            chat_session = session.query(ChatSession).filter_by(id=session_id).first()
            if chat_session:
                session.delete(chat_session)
                session.commit()
                logger.debug(f"Сессия чата {session_id} удалена")
        except Exception as e:
            session.rollback()
            logger.exception(f"Ошибка удаления сессии чата: {e}")
            raise
        finally:
            session.close()