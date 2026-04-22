"""
Парсер fedresurs.ru
"""
import re
import logging
from typing import Optional, Tuple

from seleniumbase import SB

from app.db.models import Database


logger = logging.getLogger(__name__)


class FedresursParser:
    BASE_URL = "https://fedresurs.ru"
    
    SELECTORS = {
        "search_input": 'input[formcontrolname="searchString"]',
        "result_link": "el-info-link a",
    }

    def __init__(self, db: Database):
        self.db = db

    def parse(self, inn: str, retries: int = 3) -> Tuple[Optional[str], Optional[str]]:
        for attempt in range(1, retries + 1):
            try:
                logger.info(f"Попытка {attempt}/{retries} для {inn}")
                result = self._parse_inner(inn)
                if any(result):
                    return result
            except Exception as e:
                logger.warning(f"Ошибка парсинга: {e}")
        
        logger.error(f"Не удалось спарсить {inn}")
        return None, None

    def _parse_inner(self, inn: str) -> Tuple[Optional[str], Optional[str]]:
        with SB(uc=True, headless=False) as sb:
            sb.open(self.BASE_URL)
            sb.wait_for_element_present("body", timeout=10)
            sb.sleep(2)
            
            if "403" in sb.get_page_title():
                return None, None
            
            sb.wait_for_element_present(self.SELECTORS["search_input"], timeout=10)
            sb.type(self.SELECTORS["search_input"], inn + "\n")
            sb.sleep(4)
            
            sb.wait_for_element_present(self.SELECTORS["result_link"], timeout=15)
            sb.click(self.SELECTORS["result_link"])
            sb.sleep(3)
            
            html = sb.get_page_source()
            
            case_number = self._extract_case_number(html)
            last_date = self._extract_last_date(html)
            
            if not case_number:
                case_number = self._extract_publication_number(html)
            
            self.db.add_bankrupt(inn, case_number, last_date)
            logger.info(f"Сохранено: {inn} -> {case_number}, {last_date}")
            
            return case_number, last_date

    def _extract_case_number(self, html: str) -> Optional[str]:
        match = re.search(r"Дело\s*№\s*([А-Яа-я0-9/-]+)", html)
        return match.group(1) if match else None

    def _extract_last_date(self, html: str) -> Optional[str]:
        match = re.search(r"href=\"/sfactmessages/[^\"]+\">\s*\d+\s*от\s*(\d{1,2}\.\d{1,2}\.\d{4})", html)
        return match.group(1) if match else None

    def _extract_publication_number(self, html: str) -> Optional[str]:
        match = re.search(r"href=\"/sfactmessages/[^\"]+\">\s*(\d+)\s*от", html)
        return match.group(1) if match else None