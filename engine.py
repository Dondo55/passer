"""
Основной движок парсинга с обработкой ошибок, повторными попытками и логированием
"""
import asyncio
import logging
import time
from pathlib import Path
from typing import List, Optional
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

from config import settings
from database import Database
from parsers import FedresursParser, KadArbitrParser

# Настройка логирования
def setup_logging():
    """Настройка системы логирования"""
    log_format = '%(asctime)s | %(levelname)-8s | %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'
    
    # Логирование в файл и консоль
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        datefmt=date_format,
        handlers=[
            logging.FileHandler(settings.log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    
    return logging.getLogger('parser')


logger = setup_logging()


class RetryableError(Exception):
    """Ошибка, при которой нужно повторить попытку"""
    pass


class ParserEngine:
    """
    Основной движок парсинга
    
    Особенности:
    - Экспоненциальная задержка при ошибках
    - Проверка уникальности записей
    - Параллельная обработка (с ограничением)
    - Подробное логирование
    """
    
    def __init__(
        self,
        database: Database = None,
        max_workers: int = None,
        request_delay: float = None,
        max_retries: int = None
    ):
        self.db = database or Database()
        self.max_workers = max_workers or settings.max_workers
        self.request_delay = request_delay or settings.request_delay
        self.max_retries = max_retries or settings.max_retries
        self.timeout = settings.timeout
    
    async def parse_with_retry(self, parser_class, identifier: str, source: str) -> dict:
        """
        Парсинг с повторными попытками
        
        Args:
            parser_class: Класс парсера (FedresursParser или KadArbitrParser)
            identifier: ИНН или номер дела
            source: Название источника для логов
            
        Returns:
            Словарь с результатами
        """
        last_error = None
        
        logger.info(f"Начинаем парсинг {identifier}")
        
        for attempt in range(self.max_retries):
            try:
                # Экспоненциальная задержка
                if attempt > 0:
                    delay = self.request_delay * (2 ** attempt)
                    logger.info(f"Повторная попытка через {delay:.1f} сек...")
                    await asyncio.sleep(delay)
                
                logger.info(f"Создаём парсер для {identifier}")
                
                parser = parser_class()  # Конструктор без параметров
                
                await parser.__aenter__()
                logger.info(f"Парсер создан, запускаем parse для {identifier}")
                
                result = await parser.parse(identifier)
                logger.info(f"Результат для {identifier}: {result}")
                
                await parser.__aexit__(None, None, None)
                
                # Возвращаем результат
                if 'fedresurs' in source.lower():
                    case_number, last_date, url = result
                    return {
                        'inn': identifier,
                        'case_number': case_number,
                        'last_date': last_date,
                        'source_url': url,
                        'error': None
                    }
                else:
                    last_date, document_name, url = result
                    return {
                        'case_number': identifier,
                        'last_date': last_date,
                        'document_name': document_name,
                        'source_url': url,
                        'error': None
                    }
                        
            except Exception as e:
                last_error = str(e)
                logger.warning(f"Попытка {attempt + 1}/{self.max_retries} неудачна: {e}")
        
        # Все попытки исчерпаны
        logger.error(f"Не удалось обработать {identifier} после {self.max_retries} попыток")
        return {
            'identifier': identifier,
            'error': last_error or "Max retries exceeded"
        }
    
    async def parse_fedresurs_batch(self, inn_list: List[str]) -> dict:
        """
        Пакетный парсинг fedresurs.ru
        
        Args:
            inn_list: Список ИНН
            
        Returns:
            Статистика
        """
        logger.info(f"Начинаем парсинг fedresurs.ru: {len(inn_list)} ИНН")
        
        processed = 0
        saved = 0
        errors = 0
        
        semaphore = asyncio.Semaphore(self.max_workers)
        
        async def process_one(inn: str):
            nonlocal processed, saved, errors
            
            logger.info(f"Обработка ИНН: {inn}")
            
            # Проверка уникальности ОТКЛЮЧЕНА для тестирования
            # from models import FedresursParser
            # if not self.db.is_unique_record(FedresursParser, 'inn', inn):
                logger.info(f"Пропуск {inn} - уже обработан недавно")
                processed += 1
                return
            
            async with semaphore:
                result = await self.parse_with_retry(FedresursParser, inn, "fedresurs")
                processed += 1
                
                if result.get('error'):
                    # Сохраняем с ошибкой
                    self.db.save_fedresurs_result(
                        inn=inn,
                        error_message=result['error']
                    )
                    errors += 1
                else:
                    # Сохраняем результат
                    self.db.save_fedresurs_result(
                        inn=inn,
                        case_number=result.get('case_number'),
                        last_date=result.get('last_date'),
                        source_url=result.get('source_url')
                    )
                    saved += 1
                    logger.info(f"Сохранено: {inn} -> {result.get('case_number')}")
                
                # Задержка между запросами
                await asyncio.sleep(self.request_delay)
        
        # Запускаем задачи
        tasks = [process_one(inn) for inn in inn_list]
        logger.info(f"Запущено задач: {len(tasks)}")
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        logger.info(f"Результаты: {results}")
        
        logger.info(f"fedresurs.ru завершён: обработано={processed}, сохранено={saved}, ошибок={errors}")
        return {'processed': processed, 'saved': saved, 'errors': errors}
    
    async def parse_kad_arbitr_batch(self, case_numbers: List[str]) -> dict:
        """
        Пакетный парсинг kad.arbitr.ru
        
        Args:
            case_numbers: Список номеров дел
            
        Returns:
            Статистика
        """
        logger.info(f"Начинаем парсинг kad.arbitr.ru: {len(case_numbers)} дел")
        
        processed = 0
        saved = 0
        errors = 0
        
        semaphore = asyncio.Semaphore(self.max_workers)
        
        async def process_one(case_num: str):
            nonlocal processed, saved, errors
            
            # Проверка уникальности
            if not self.db.is_unique_record('kad', 'case_number', case_num):
                logger.info(f"Пропуск {case_num} - уже обработан недавно")
                processed += 1
                return
            
            async with semaphore:
                result = await self.parse_with_retry(KadArbitrParser, case_num, "kad.arbitr")
                processed += 1
                
                if result.get('error'):
                    self.db.save_kad_arbitr_result(
                        case_number=case_num,
                        error_message=result['error']
                    )
                    errors += 1
                else:
                    self.db.save_kad_arbitr_result(
                        case_number=case_num,
                        last_date=result.get('last_date'),
                        document_name=result.get('document_name'),
                        source_url=result.get('source_url')
                    )
                    saved += 1
                    logger.info(f"Сохранено: {case_num} -> {result.get('document_name')}")
                
                await asyncio.sleep(self.request_delay)
        
        tasks = [process_one(cn) for cn in case_numbers]
        await asyncio.gather(*tasks, return_exceptions=True)
        
        logger.info(f"kad.arbitr.ru завершён: обработано={processed}, сохранено={saved}, ошибок={errors}")
        return {'processed': processed, 'saved': saved, 'errors': errors}
    
    def run(self, inn_list: List[str] = None, case_numbers: List[str] = None):
        """
        Запуск парсинга
        
        Args:
            inn_list: Список ИНН для fedresurs
            case_numbers: Список номеров дел для kad.arbitr
        """
        logger.info("="*60)
        logger.info("Запуск парсера банкротств")
        logger.info("="*60)
        
        start_time = datetime.now()
        
        # Создаём event loop для asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            if inn_list:
                loop.run_until_complete(self.parse_fedresurs_batch(inn_list))
            
            if case_numbers:
                loop.run_until_complete(self.parse_kad_arbitr_batch(case_numbers))
                
        except Exception as e:
            logger.exception(f"Критическая ошибка: {e}")
        finally:
            loop.close()
        
        duration = datetime.now() - start_time
        logger.info(f"Общее время работы: {duration}")
        logger.info("="*60)
