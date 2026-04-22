"""
Точка входа
"""
import logging
import sys
import json
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


def load_input_data(filepath: str):
    try:
        import openpyxl
        wb = openpyxl.load_workbook(filepath)
        ws = wb.active
        inns = []
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row[0]:
                inns.append(str(row[0]))
        return inns
    except:
        return ["7707083893"]


def main():
    logger.info("=== Запуск парсера ===")
    
    from app.db.models import Database
    from app.parsers.fedresurs import FedresursParser
    
    config = {'db_url': 'sqlite:///bankruptcy.db', 'input_file': 'data/input.xlsx'}
    db = Database(config['db_url'])
    
    inns = load_input_data(config['input_file'])
    parser = FedresursParser(db)
    
    results = []
    for inn in inns:
        case_num, last_date = parser.parse(inn)
        results.append({
            'source': 'fedresurs',
            'inn': inn,
            'case_number': case_num,
            'last_date': last_date,
        })
        logger.info(f"Результат: {inn} -> {case_num}, {last_date}")
    
    # Сохранить JSON
    os.makedirs('data', exist_ok=True)
    with open('data/output.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    logger.info(f"=== Готово! Обработано {len(results)} ===")


if __name__ == "__main__":
    main()