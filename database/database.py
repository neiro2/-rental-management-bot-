from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from typing import Optional
import logging
from config import Config

from .models import Base

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Менеджер базы данных"""
    
    def __init__(self):
        self.engine = None
        self.SessionLocal = None
        self._setup_database()
    
    def _setup_database(self):
        """Настройка подключения к базе данных"""
        try:
            self.engine = create_engine(Config.DATABASE_URL)
            self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
            logger.info("Подключение к базе данных установлено")
        except Exception as e:
            logger.error(f"Ошибка подключения к базе данных: {e}")
            raise
    
    def create_tables(self):
        """Создание всех таблиц"""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Таблицы базы данных созданы")
        except Exception as e:
            logger.error(f"Ошибка создания таблиц: {e}")
            raise
    
    def get_session(self) -> Session:
        """Получение сессии базы данных"""
        if not self.SessionLocal:
            raise RuntimeError("База данных не инициализирована")
        return self.SessionLocal()
    
    def close_session(self, session: Session):
        """Закрытие сессии"""
        if session:
            session.close()
    
    def execute_with_session(self, func):
        """Выполнение функции с автоматическим управлением сессией"""
        session = self.get_session()
        try:
            result = func(session)
            session.commit()
            return result
        except Exception as e:
            session.rollback()
            logger.error(f"Ошибка выполнения операции с БД: {e}")
            raise
        finally:
            self.close_session(session)
    
    def health_check(self) -> bool:
        """Проверка состояния базы данных"""
        try:
            with self.engine.connect() as connection:
                connection.execute("SELECT 1")
            return True
        except Exception as e:
            logger.error(f"Ошибка проверки состояния БД: {e}")
            return False

# Глобальный экземпляр менеджера БД
db_manager = DatabaseManager() 