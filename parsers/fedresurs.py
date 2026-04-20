"""
Парсер для fedresurs.ru
Выбор Playwright обоснован:
- Сайт использует JavaScript для рендеринга контента
- Динамическая загрузка данных через AJAX
- Требуется ожидание элементов и работа с Shadow DOM
"""
import asyncio
import re
from typing import Optional, Tuple
from playwright.async_api import async_playwright, Page, TimeoutError as PlaywrightTimeout


class FedresursParser:
    """Парсер для сайта fedresurs.ru"""
    
    BASE_URL = "https://fedresurs.ru"
    SEARCH_URL = "https://fedresurs.ru/searchIndex"
    
    def __init__(self, timeout: int = 30, user_agent: str = None):
        self.timeout = timeout * 1000  # в миллисекунды
        self.user_agent = user_agent or (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
        self.browser = None
        self.context = None
        self.page = None
    
    async def __aenter__(self):
        """Инициализация браузера при входе в контекст"""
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
        """Закрытие браузера при выходе"""
        if self.page:
            await self.page.close()
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
    
    async def parse(self, inn: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """
        Парсинг данных по ИНН с fedresurs.ru
        
        Args:
            inn: ИНН для поиска
            
        Returns:
            Кортеж (номер_дела, последняя_дата, урл)
        """
        try:
            # Переходим на страницу поиска
            await self.page.goto(self.SEARCH_URL, timeout=self.timeout)
            
            # Ждём загрузки поля поиска
            await self.page.wait_for_selector(
                'input[name="search"]',
                timeout=self.timeout
            )
            
            # Вводим ИНН
            await self.page.fill('input[name="search"]', inn)
            await self.page.wait_for_timeout(500)
            
            # Нажимаем Enter для поиска
            await self.page.press('input[name="search"]', 'Enter')
            
            # Ждём результатов (может быть несколько)
            await self.page.wait_for_selector(
                '.search-results, .sro-list, .content-card',
                timeout=self.timeout
            )
            
            # Ищем ссылки на карточки должников
            cards = await self.page.query_selector_all('.sro-list__item, .content-card__item')
            
            if not cards:
                # П��обуем другой селектор
                cards = await self.page.query_selector_all('a[href*="/sro/"]')
            
            case_number = None
            last_date = None
            source_url = self.page.url
            
            if cards:
                # Берем первую карточку
                first_card = cards[0]
                
                # Кликаем для открытия деталей
                await first_card.click()
                await self.page.wait_for_timeout(1000)
                
                # Ищем информацию о банкротстве
                bankruptcy_tab = await self.page.query_selector(
                    'text=Сведения о банкротстве,a:has-text("Банкротство")'
                )
                
                if bankruptcy_tab:
                    await bankruptcy_tab.click()
                    await self.page.wait_for_timeout(1000)
                
                # Ищем номер дела
                case_elem = await self.page.query_selector(
                    'text=/Дело №|Номер дела/'
                )
                if case_elem:
                    case_text = await case_elem.text_content()
                    match = re.search(r'(А?\d+[-/]\d+[/]\d+)', case_text or '')
                    if match:
                        case_number = match.group(1)
                
                # Ищем последнюю дату
                # Обычно это последняя запись в хронологии
                date_elems = await self.page.query_selector_all(
                    'time, [class*="date"]:text(), .timeline-item'
                )
                
                dates = []
                for elem in date_elems:
                    text = await elem.text_content()
                    # Ищем даты в формате ДД.ММ.ГГГГ или ДД.ММ.ГГГГГ
                    date_match = re.search(r'(\d{1,2}\.\d{1,2}\.20\d{2})', text or '')
                    if date_match:
                        dates.append(date_match.group(1))
                
                if dates:
                    last_date = dates[-1]  # Последняя дата
            
            return case_number, last_date, source_url
            
        except PlaywrightTimeout:
            return None, "Timeout", None
        except Exception as e:
            return None, str(e), None
    
    async def close(self):
        """Принудительное закрытие"""
        await self.__aexit__(None, None, None)