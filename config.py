"""
Конфигурация приложения
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # База данных
    database_url: str = Field(
        default="sqlite:///./bankruptcy.db",
        description="URL для подключения к БД"
    )
    
    # Настройки парсинга
    max_workers: int = Field(default=5, description="Максимум параллельных запросов")
    request_delay: float = Field(default=1.0, description="Задержка между запросами (сек)")
    timeout: int = Field(default=30, description="Таймаут запроса (сек)")
    max_retries: int = Field(default=3, description="Максимум попыток при ошибке")
    
    # Файлы
    input_file: str = Field(default="input.xlsx", description="Файл с ИНН")
    log_file: str = Field(default="parser.log", description="Файл логов")
    
    # User-Agent
    user_agent: str = Field(
        default="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        description="User-Agent для запросов"
    )
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
