"""
Парсер kad.arbitr.ru
"""
import re
import logging
from typing import Optional, Tuple
from seleniumbase import SB


logger = logging.getLogger(__name__)


class KadArbitrParser:
    """Парсер kad.arbitr.ru"""
    
    BASE_URL = "https://kad.arbitr.ru"
    
    SELECTORS = {
        'search_input': '#sug-cases input',
        'case_link': "a[href*='/case/']",
        'chrono_tab': "div.b-case-chrono-button-shadow",
        'date_item': "#chrono_ed_content > ul > li:first-child > p",
        'doc_item': "#chrono_ed_content > ul > li:first-child > a",
    }

    def __init__(self, db):
        self.db = db

    def parse(self, case_number: str, retries: int = 3) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        for attempt in range(retries):
            try:
                return self._parse_inner(case_number)
            except Exception as e:
                logger.warning(f"Попытка {attempt+1}: {e}")
                if attempt < retries - 1:
                    pass
        logger.error(f"Не удалось спарсить {case_number}")
        return None, None, None

    def _parse_inner(self, case_number: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        logger.info(f"Парсинг kad.arbitr: {case_number}")
        
        with SB(uc=True, headless=False) as sb:
            sb.open(self.BASE_URL)
            sb.sleep(2)
            
            # Поиск
            sb.wait_for_element(self.SELECTORS['search_input'], timeout=10)
            sb.type(self.SELECTORS['search_input'], case_number + "\n")
            sb.sleep(4)
            
            # Открытие дела
            last_date, doc_name, doc_url = self._extract_case_data(sb, case_number)
            
            return last_date, doc_name, doc_url

    def _extract_case_data(self, sb, case_number: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        try:
            sb.wait_for_element(self.SELECTORS['case_link'], timeout=5)
            sb.click(self.SELECTORS['case_link'])
            sb.sleep(2)
        except Exception as e:
            logger.warning(f"Ссылка на дело не найдена: {e}")
            return None, None, None
        
        # Вкладка Электронное дело
        try:
            sb.click(self.SELECTORS['chrono_tab'])
            sb.sleep(2)
        except:
            pass
        
        # Дата
        last_date = None
        try:
            elem = sb.find_element(self.SELECTORS['date_item'])
            if elem:
                last_date = elem.text
        except:
            pass
        
        # Документ
        doc_name = None
        doc_url = None
        try:
            elem = sb.find_element(self.SELECTORS['doc_item'])
            if elem:
                doc_name = elem.text
                doc_url = elem.get_attribute('href')
        except:
            pass
        
        # Сохранение
        self.db.add_arbitr_case(case_number, last_date, doc_name, doc_url)
        logger.info(f"Сохранено: {case_number} -> {last_date}")
        
        return last_date, doc_name, doc_url