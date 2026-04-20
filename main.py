#!/usr/bin/env python
"""
Точка входа в приложение парсинга банкротств
"""
import argparse
import asyncio
import logging
import sys
from pathlib import Path

from config import settings
from database import Database
from engine import ParserEngine

logger = logging.getLogger('parser')


def parse_arguments():
    """Разбор аргументов командной строки"""
    parser = argparse.ArgumentParser(
        description='Парсер данных о банкротствах'
    )
    
    parser.add_argument(
        '--source',
        choices=['fedresurs', 'kad', 'all'],
        default='all',
        help='Источник для парсинга'
    )
    
    parser.add_argument(
        '--input',
        type=str,
        default=None,
        help='Путь к Excel файлу с данными'
    )
    
    parser.add_argument(
        '--db-url',
        type=str,
        default=None,
        help='URL базы данных'
    )
    
    parser.add_argument(
        '--sqlite',
        action='store_true',
        help='Использовать SQLite'
    )
    
    parser.add_argument(
        '--workers',
        type=int,
        default=None,
        help='Количество параллельных потоков'
    )
    
    parser.add_argument(
        '--delay',
        type=float,
        default=None,
        help='Задержка между запросами (сек)'
    )
    
    return parser.parse_args()


def main():
    """Главная функция"""
    args = parse_arguments()
    
    from datetime import datetime
    from utils import read_inn_from_excel, read_case_numbers_from_excel, validate_inn, validate_case_number
    
    logger.info("="*60)
    logger.info("Парсер банкротств")
    logger.info("="*60)
    logger.info(f"Время запуска: {datetime.now():%Y-%m-%d %H:%M:%S}")
    
    # URL БД
    if args.sqlite:
        db_url = "sqlite:///./bankruptcy.db"
        logger.info("Режим SQLite")
    else:
        db_url = args.db_url or settings.database_url
    
    # Инициализация
    db = Database(db_url)
    engine = ParserEngine(
        database=db,
        max_workers=args.workers,
        request_delay=args.delay
    )
    
    # Загрузка данных
    input_file = args.input or settings.input_file
    
    inn_list = []
    case_numbers = []
    
    if Path(input_file).exists():
        from utils import read_inn_from_excel, read_case_numbers_from_excel
        
        if args.source in ['fedresurs', 'all']:
            inn_list = read_inn_from_excel(input_file)
            inn_list = [inn for inn in inn_list if validate_inn(inn)]
            logger.info(f"Загружено {len(inn_list)} ИНН")
        
        if args.source in ['kad', 'all']:
            case_numbers = read_case_numbers_from_excel(input_file)
            case_numbers = [cn for cn in case_numbers if validate_case_number(cn)]
            logger.info(f"Загружено {len(case_numbers)} номеров дел")
    else:
        inn_list = ['231138771115']
        case_numbers = ['А32-28873/2024']
        logger.info("Тестовые данные")
    
    # Запуск
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        if args.source in ['fedresurs', 'all']:
            loop.run_until_complete(engine.parse_fedresurs_batch(inn_list))
        
        if args.source in ['kad', 'all']:
            loop.run_until_complete(engine.parse_kad_arbitr_batch(case_numbers))
    finally:
        loop.close()
    
    logger.info("Парсинг завершён")


if __name__ == '__main__':
    main()