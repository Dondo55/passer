# Bankruptcy Parser

Парсер данных о банкротствах с сайтов fedresurs.ru и kad.arbitr.ru.

##  Стек технологий

- **Python 3.11+** - язык программирования
- **Playwright** - фреймворк для парсинга (выбран за поддержку JavaScript)
- **SQLAlchemy 2.0** - ORM для работы с БД
- **PostgreSQL/SQLite** - реляционная СУБД
- **Docker + Docker Compose** - контейнеризация

## Выбор Playwright

fedresurs.ru и kad.arbitr.ru используют JavaScript для рендеринга контента. Обычные библиотеки типа requests/BeautifulSoup не смогут получить данные. Playwright позволяет:
- Работать с динамическим контентом
- Ждать загрузки элементов
- Обрабатывать AJAX-запросы

##  Функции

- Парсинг ИНН с fedresurs.ru (номер дела, последняя дата)
- Парсинг номеров дел с kad.arbitr.ru (дата, документ)
- Повторные попытки при ошибках (экспоненциальная задержка)
- Проверка уникальности записей
- Параллельная обработка (ограничение нагрузки)
- Подробное логирование
- Сохранение в PostgreSQL/SQLite

##  Установка

### Локально

```bash
# Клонировать репозиторий
git clone https://github.com/your-repo/bankruptcy-parser.git
cd bankruptcy-parser

# Создать виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate  # Windows

# Установить зависимости
pip install -r requirements.txt

# Запустить браузеры Playwright
playwright install chromium
playwright install-deps
```

### Через Docker

```bash
docker-compose up -d
```

##  Запуск

### Локально (SQLite)

```bash
python main.py --sqlite
```

### Локально (PostgreSQL)

```bash
# Сначала поднимите PostgreSQL
docker run -d -e POSTGRES_PASSWORD=postgres postgres:15
# или через docker-compose
docker-compose up -d db

# Запустите парсер
python main.py --db-url postgresql://postgres:postgres@localhost:5432/bankruptcy
```

### Docker

```bash
# Создайте файл input.xlsx в папке data/
# Запустите
docker-compose up --build
```

## Конфигурация

Создайте файл `.env`:

```env
DATABASE_URL=sqlite:///./bankruptcy.db
MAX_WORKERS=5
REQUEST_DELAY=1.0
TIMEOUT=30
MAX_RETRIES=3
INPUT_FILE=data/input.xlsx
LOG_FILE=parser.log
```

## Структура проекта

```
.
├── config.py          # Конфигурация
├── database.py        # Работа с БД (SQLAlchemy)
├── models.py         # Модели SQLAlchemy
├── engine.py         # Основной движок парсинга
├── parsers/         # Парсеры для каждого сайта
│   ├── fedresurs.py
│   └── kad_arbitr.py
├── utils.py         # Утилиты
├── main.py         # Точка входа
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Использование

### Командная строка

```bash
# Парсинг fedresurs
python main.py --source fedresurs --input data/inn.xlsx

# Парсинг kad.arbitr  
python main.py --source kad --input data/cases.xlsx

# Оба источника
python main.py --source all

# Тестовый запуск
python main.py --sqlite
```

### Docker Compose

Создайте файл `data/input.xlsx` с колонкой ИНН:

| inn |
|-----|
| 231138771115 |
| ... |

```bash
docker-compose up --build
```

## Структура БД

### fedresurs_bankruptcy
- `id` - ID записи
- `inn` - ИНН
- `case_number` - Номер дела
- `last_date` - Последняя дата
- `parsed_at` - Дата парсинга
- `source_url` - Источник
- `error_message` - Ошибка

### kad_arbitr_bankruptcy
- `id` - ID записи
- `case_number` - Номер дела
- `last_date` - Последняя дата
- `document_name` - Название документа
- `parsed_at` - Дата парсинга

## Логирование

Логи сохраняются в файл `parser.log` и выводятся в консоль.

```
2024-01-15 10:30:00 | INFO | Начинаем парсинг fedresurs.ru: 1 ИНН
2024-01-15 10:30:05 | INFO | Сохранено: 231138771115 -> А32-28873/2024
```

## Лицензия

MIT