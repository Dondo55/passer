"""
Утилиты для работы с файлами
"""
import logging
from pathlib import Path
from typing import List, Optional

try:
    import openpyxl
except ImportError:
    openpyxl = None


logger = logging.getLogger('parser')


def read_inn_from_excel(file_path: str) -> List[str]:
    """
    Чтение ИНН из Excel файла
    
    Args:
        file_path: Путь к файлу
        
    Returns:
        Список ИНН
    """
    if not openpyxl:
        logger.error("openpyxl не установлен")
        return []
    
    inn_list = []
    
    try:
        wb = openpyxl.load_workbook(file_path)
        ws = wb.active
        
        # Читаем ИНН из первой колонки
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row[0]:
                inn = str(row[0]).strip()
                if inn:
                    inn_list.append(inn)
        
        logger.info(f"Прочитано {len(inn_list)} ИНН из {file_path}")
        
    except Exception as e:
        logger.error(f"Ошибка чтения Excel: {e}")
    
    return inn_list


def read_case_numbers_from_excel(file_path: str) -> List[str]:
    """
    Чтение номеров дел из Excel файла
    
    Args:
        file_path: Путь к файлу
        
    Returns:
        Список номеров дел
    """
    if not openpyxl:
        logger.error("openpyxl не установлен")
        return []
    
    case_numbers = []
    
    try:
        wb = openpyxl.load_workbook(file_path)
        ws = wb.active
        
        # Читаем номера дел из первой колонки
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row[0]:
                case_num = str(row[0]).strip()
                if case_num:
                    case_numbers.append(case_num)
        
        logger.info(f"Прочитано {len(case_numbers)} номеров дел из {file_path}")
        
    except Exception as e:
        logger.error(f"Ошибка чтения Excel: {e}")
    
    return case_numbers


def validate_inn(inn: str) -> bool:
    """
    Валидация ИНН
    
    Args:
        inn: ИНН для проверки
        
    Returns:
        True если валиден
    """
    # Убираем пробелы и нечисловые символы
    inn_clean = ''.join(c for c in inn if c.isdigit())
    
    # ИНН должен быть 10 или 12 цифр
    return len(inn_clean) in [10, 12]


def validate_case_number(case_num: str) -> bool:
    """
    Валидация номера дела
    
    Args:
        case_num: Номер дела
        
    Returns:
        True если валиден
    """
    # Пример: А32-28873/2024
    import re
    pattern = r'^[А-Яа-яA-Za-z]\d{2}-\d+/\d{4}$'
    return bool(re.match(pattern, case_num))
