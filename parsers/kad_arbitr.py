"""
Парсер для kad.arbitr.ru
Выбор Playwright обоснован:
- Сайт использует JavaScript и динамическую загрузку
- Требуется ожидание загрузки таблиц и документов
"""
import asyncio
import re
from typing import Optional, Tuple
from playwright.async_api import TimeoutError as PlaywrightTimeout


class KadArbitrParser:
    """Парсер для сайта kad.arbitr.ru"""
    
    BASE_URL = "https://kad.arbitr.ru"
    SEARCH_URL = "https://kad.arbitr.ru"
    
    def __init__(self, timeout: int = 30, user_agent: str = None):
        self.timeout = timeout * 1000
        self.user_agent = user_agent or (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
        self.browser = None
        self.context = None
        self.page = None
    
    async def __aenter__(self):
        """Инициализация браузера"""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled']
        )
        self.context = await self.browser.new_context(
            user_agent=self.user_agent,
            viewport={'width': 1920, 'height': 1080}
        )
        self.page = await self.context.new_page()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Закрытие браузера"""
        if self.page:
            await self.page.close()
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
    
    async def parse(self, case_number: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """
        Парсинг данных по номеру дела с kad.arbitr.ru
        
        Args:
            case_number: Номер дела (например, А32-28873/2024)
            
        Returns:
            Кортеж (последняя_дата, наименование_документа, урл)
        """
        try:
            # Переходим на главную страницу
            await self.page.goto(self.SEARCH_URL, timeout=self.timeout)
            
            # Ждём поля поиска
            await self.page.wait_for_selector(
                'input[id*="search"], input[name*="search"]',
                timeout=self.timeout
            )
            
            # Вводим номер дела
            search_input = await self.page.query_selector(
                'input[id*="search"], input[name*="search"]'
            )
            if search_input:
                await search_input.fill(case_number)
                await self.page.wait_for_timeout(500)
                await self.page.press('input[id*="search"], input[name*="search"]', 'Enter')
            
            # Ждём результатов
            await self.page.wait_for_selector(
                'a[href*="/codes/"], .b-search-results, .search-result',
                timeout=self.timeout
            )
            
            # Кликаем по делу
            case_link = await self.page.query_selector(
                f'a[href*="{case_number}"]'
            )
            if case_link:
                await case_link.click()
                await self.page.wait_for_timeout(2000)
            
            # Переходим на вкладку Электронное дело
            electronic_case = await self.page.query_selector(
                'text=Электронное дело,a:has-text("Электрон")'
            )
            if electronic_case:
                await electronic_case.click()
                await self.page.wait_for_timeout(1000)
            
            # Ищем последнюю дату и документ
            last_date = None
            document_name = None
            
            # Ищем таблицу с документами
            docs = await self.page.query_selector_all(
                'tr, .document-row, .doc-item'
            )
            
            if docs:
                # Берём последний документ (самая свежая дата)
                last_doc = docs[-1]
                
                # Ищем дату
                date_elem = await last_doc.query_selector(
                    'td:first-child, .doc-date, [class*="date"]'
                )
                if date_elem:
                    date_text = await date_elem.text_content()
                    match = re.search(r'(\d{1,2}\.\d{1,2}\.20\d{2})', date_text or '')
                    if match:
                        last_date = match.group(1)
                
                # Ищем наименование документа
                name_elem = await last_doc.query_selector(
                    'td:last-child, .doc-name, [class*="name"]'
                )
                if name_elem:
                    document_name = await name_elem.text_content()
            
            source_url = self.page.url
            
            return last_date, document_name, source_url
            
        except PlaywrightTimeout:
            return "Timeout", None, None
        except Exception as e:
            return str(e), None, None
    
    async def close(self):
        """Принудительное закрытие"""
        await self.__aexit__(None, None, None)