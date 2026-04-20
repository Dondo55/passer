FROM python:3.11-slim

# Установка системных зависимостей для Playwright
RUN apt-get update && apt-get install -y \
    wget \
    gnupg \
    locales \
    && rm -rf /var/lib/apt/lists/*

# Установка Playwright
RUN pip install -U pip && \
    pip install playwright && \
    playwright install chromium && \
    playwright install-deps

# Установка зависимостей проекта
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Настройка локали
ENV LANG=ru_RU.UTF-8
ENV LC_ALL=ru_RU.UTF-8

# Копирование кода
COPY . .

# Создание директории для данных
RUN mkdir -p /app/data

# По умолчанию запускается скрипт
CMD ["python", "main.py"]