# Парсеры банкротства

Парсинг данных с fedresurs.ru и kad.arbitr.ru

## Стек

- Python 3.11+
- Selenium (seleniumbase) - обход антибот защиты
- SQLAlchemy 2.0
- SQLite / PostgreSQL
- Docker + docker-compose
- Structured logging

## Запуск

### Локально

```bash
pip install -r requirements.txt
python app/main.py
```

### Docker

```bash
docker-compose up --build
```

## Структура проекта

- `app/parsers/` - парсеры fedresurs и kad.arbitr
- `app/db/` - работа с БД
- `app/models.py` - SQLAlchemy модели
- `config/` - конфигурация
- `data/` - входные/выходные данные

## Входные данные

Файл `data/input.xlsx` с колонками:
- `inn` - ИНН для fedresurs
- `case_number` - номера дел для kad.arbitr

## Выходные данные

JSON в `data/output.json`:
```json
{
  "source": "fedresurs",
  "id": "7707083893",
  "case_number": "33391279",
  "last_date": "22.01.2026"
}
```