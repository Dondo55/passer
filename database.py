"""
Работа с базой данных
"""
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy import create_engine
from contextlib import contextmanager
from typing import Generator

from config import settings
from models import Base, get_engine, create_tables


class Database:
    """Класс для работы с базой данных"""
    
    def __init__(self, database_url: str = None):
        self.database_url = database_url or settings.database_url
        self.engine = get_engine(self.database_url)
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )
        # Создаём таблицы при инициализации
        create_tables(self.engine)
    
    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """Получение сессии БД через контекстный менеджер"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def is_unique_record(self, table_class, identifier_field, identifier_value) -> bool:
        """Проверка уникальности записи"""
        with self.get_session() as session:
            from sqlalchemy import select
            from datetime import datetime, timedelta
            
            # Провяеряем записи за последние 24 часа
            yesterday = datetime.utcnow() - timedelta(days=1)
            
            # Получаем имя таблицы
            table_name = getattr(table_class, '__tablename__', str(table_class))
            
            if table_name == "fedresurs_bankruptcy":
                stmt = select(table_class).where(
                    table_class.inn == identifier_value,
                    table_class.parsed_at >= yesterday
                )
            else:
                stmt = select(table_class).where(
                    table_class.case_number == identifier_value,
                    table_class.parsed_at >= yesterday
                )
            
            result = session.execute(stmt).first()
            return result is None
    
    def save_fedresurs_result(
        self,
        inn: str,
        case_number: str = None,
        last_date: str = None,
        source_url: str = None,
        error_message: str = None
    ):
        """Сохранение результата парсинга fedresurs"""
        from models import FedresursParser
        from datetime import datetime
        
        with self.get_session() as session:
            record = FedresursParser(
                inn=inn,
                case_number=case_number,
                last_date=last_date,
                source_url=source_url,
                error_message=error_message,
                parsed_at=datetime.utcnow()
            )
            session.add(record)
    
    def save_kad_arbitr_result(
        self,
        case_number: str,
        last_date: str = None,
        document_name: str = None,
        source_url: str = None,
        error_message: str = None
    ):
        """Сохранение результата парсинга kad.arbitr.ru"""
        from models import KadArbitrParser
        from datetime import datetime
        
        with self.get_session() as session:
            record = KadArbitrParser(
                case_number=case_number,
                last_date=last_date,
                document_name=document_name,
                source_url=source_url,
                error_message=error_message,
                parsed_at=datetime.utcnow()
            )
            session.add(record)


# Глобальный экземпляр БД
db = Database()