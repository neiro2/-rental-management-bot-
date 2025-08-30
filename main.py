#!/usr/bin/env python3
"""
Главный файл для запуска Telegram-бота управления арендой и коммунальными платежами
"""

import sys
import os
import logging
from pathlib import Path

# Добавляем корневую директорию в путь
sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from database.excel_database import excel_db
from bot import RentalBot

def setup_logging():
    """Настройка логирования"""
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    logging.basicConfig(
        level=getattr(logging, Config.LOG_LEVEL),
        format=log_format,
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('rental_bot.log', encoding='utf-8')
        ]
    )

def check_dependencies():
    """Проверка зависимостей"""
    try:
        import telegram
        import pandas
        import openpyxl
        import reportlab
        logging.info("Все зависимости установлены")
    except ImportError as e:
        logging.error(f"Отсутствует зависимость: {e}")
        logging.error("Установите зависимости: pip install -r requirements.txt")
        sys.exit(1)

def init_database():
    """Инициализация базы данных"""
    try:
        # Excel база данных инициализируется автоматически
        logging.info("Excel база данных инициализирована")
        
    except Exception as e:
        logging.error(f"Ошибка инициализации БД: {e}")
        sys.exit(1)

def main():
    """Главная функция"""
    try:
        # Настройка логирования
        setup_logging()
        logging.info("Запуск приложения...")
        
        # Проверка зависимостей
        check_dependencies()
        
        # Проверка конфигурации
        Config.validate()
        logging.info("Конфигурация проверена")
        
        # Инициализация БД
        init_database()
        
        # Создание и запуск бота
        bot = RentalBot()
        logging.info("Бот создан, запуск...")
        bot.run()
        
    except KeyboardInterrupt:
        logging.info("Приложение остановлено пользователем")
    except Exception as e:
        logging.error(f"Критическая ошибка: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main() 