"""
Утилиты
"""
import logging
import time
from functools import wraps
from typing import Callable


logger = logging.getLogger(__name__)


def retry_with_backoff(
    max_retries: int = 3, 
    base_delay: float = 1.0, 
    backoff_factor: float = 2.0
):
    """
    Декоратор retry с экспоненциальной задержкой
    """
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        delay = base_delay * (backoff_factor ** attempt)
                        logger.warning(
                            f"Попытка {attempt+1}/{max_retries} неудачна. "
                            f"Повтор через {delay:.1f}с: {e}"
                        )
                        time.sleep(delay)
                    else:
                        logger.error(
                            f"Все попытки исчерпаны: {e}"
                        )
            raise last_exception
        return wrapper
    return decorator


def load_config():
    """Загрузка конфигурации"""
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    return {
        'db_url': os.getenv('DB_URL', 'sqlite:///bankruptcy.db'),
        'log_level': os.getenv('LOG_LEVEL', 'INFO'),
        'max_workers': int(os.getenv('MAX_WORKERS', '3')),
        'retry_count': int(os.getenv('RETRY_COUNT', '3')),
        'input_file': os.getenv('INPUT_FILE', 'data/input.xlsx'),
        'output_file': os.getenv('OUTPUT_FILE', 'data/output.json'),
    }