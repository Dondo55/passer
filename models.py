"""
Модели базы данных SQLAlchemy
"""
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, Text, Index, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from typing import Optional


class Base(DeclarativeBase):
    pass


class FedresursParser(Base):
    """Модель для парсинга fedresurs.ru"""
    __tablename__ = "fedresurs_bankruptcy"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    inn: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    case_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    last_date: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    parsed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    __table_args__ = (
        Index('idx_inn_parsed', 'inn', 'parsed_at'),
    )


class KadArbitrParser(Base):
    """Модель для парсинга kad.arbitr.ru"""
    __tablename__ = "kad_arbitr_bankruptcy"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_number: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    last_date: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    document_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parsed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    __table_args__ = (
        Index('idx_case_parsed', 'case_number', 'parsed_at'),
    )


class ParseTask(Base):
    """Модель для отслеживания задач парсинга"""
    __tablename__ = "parse_tasks"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False)  # 'fedresurs' или 'kad'
    identifier: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending, completed, failed
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    __table_args__ = (
        Index('idx_source_identifier', 'source', 'identifier'),
    )


def get_engine(database_url: str):
    """Создание движка базы данных"""
    return create_engine(
        database_url,
        echo=False,
        pool_pre_ping=True
    )


def create_tables(engine):
    """Создание всех таблиц"""
    Base.metadata.create_all(engine)
