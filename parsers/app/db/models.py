"""
Модели БД - SQLAlchemy 2.0
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, create_engine, Index
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


class Bankrupt(Base):
    """Банкротства с fedresurs.ru"""
    __tablename__ = 'bankrupts'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    inn = Column(String(20), nullable=False, index=True)
    case_number = Column(String(50))
    last_date = Column(String(20))
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index('ix_bankrupts_inn', 'inn'),
    )


class ArbitrCase(Base):
    """Дела с kad.arbitr.ru"""
    __tablename__ = 'arbitr_cases'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    case_number = Column(String(50), nullable=False, index=True)
    last_date = Column(String(20))
    document_name = Column(String(500))
    document_url = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index('ix_arbitr_case_number', 'case_number'),
    )


class Database:
    """Работа с БД"""
    
    def __init__(self, db_url: str = "sqlite:///bankruptcy.db"):
        self.engine = create_engine(db_url)
        self.Session = sessionmaker(bind=self.engine)
        Base.metadata.create_all(self.engine)
    
    def add_bankrupt(self, inn: str, case_number: str = None, last_date: str = None):
        session = self.Session()
        try:
            # Проверка уникальности
            existing = session.query(Bankrupt).filter(Bankrupt.inn == inn).first()
            if existing:
                existing.case_number = case_number
                existing.last_date = last_date
            else:
                b = Bankrupt(inn=inn, case_number=case_number, last_date=last_date)
                session.add(b)
            session.commit()
        finally:
            session.close()
    
    def add_arbitr_case(self, case_number: str, last_date: str = None, 
                     document_name: str = None, document_url: str = None):
        session = self.Session()
        try:
            existing = session.query(ArbitrCase).filter(
                ArbitrCase.case_number == case_number
            ).first()
            if existing:
                existing.last_date = last_date
                existing.document_name = document_name
                existing.document_url = document_url
            else:
                c = ArbitrCase(
                    case_number=case_number,
                    last_date=last_date,
                    document_name=document_name,
                    document_url=document_url
                )
                session.add(c)
            session.commit()
        finally:
            session.close()
    
    def get_all_bankrupts(self):
        session = self.Session()
        try:
            return session.query(Bankrupt).all()
        finally:
            session.close()
    
    def get_all_arbitr_cases(self):
        session = self.Session()
        try:
            return session.query(ArbitrCase).all()
        finally:
            session.close()