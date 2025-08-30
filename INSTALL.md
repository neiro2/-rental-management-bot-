# Инструкция по установке и настройке

## Требования

- Python 3.8+
- PostgreSQL 12+
- Telegram Bot Token

## Установка

### 1. Клонирование проекта
```bash
git clone <repository-url>
cd Проект Таргет
```

### 2. Создание виртуального окружения
```bash
python -m venv venv
```

### 3. Активация виртуального окружения

**Windows:**
```bash
venv\Scripts\activate
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

### 4. Установка зависимостей
```bash
pip install -r requirements.txt
```

### 5. Настройка базы данных PostgreSQL

1. Создайте базу данных:
```sql
CREATE DATABASE rental_bot_db;
```

2. Создайте пользователя (опционально):
```sql
CREATE USER rental_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE rental_bot_db TO rental_user;
```

### 6. Настройка переменных окружения

1. Скопируйте файл `envExample.txt` в `.env`
2. Заполните необходимые переменные:

```env
# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
ADMIN_USER_ID=your_admin_user_id_here

# Database Configuration
DATABASE_URL=postgresql://username:password@localhost:5432/rental_bot_db

# App Configuration
DEBUG=True
LOG_LEVEL=INFO
```

### 7. Получение Telegram Bot Token

1. Найдите @BotFather в Telegram
2. Отправьте команду `/newbot`
3. Следуйте инструкциям для создания бота
4. Скопируйте полученный токен в `.env`

### 8. Получение Admin User ID

1. Найдите @userinfobot в Telegram
2. Отправьте любое сообщение
3. Скопируйте ваш ID в `.env`

## Запуск

### Запуск бота
```bash
python main.py
```

### Проверка работы
1. Найдите вашего бота в Telegram
2. Отправьте команду `/start`
3. Если вы указаны как администратор, откроется главное меню

## Структура проекта

```
Проект Таргет/
├── bot.py                 # Основной файл бота
├── main.py               # Точка входа
├── config.py             # Конфигурация
├── requirements.txt      # Зависимости
├── envExample.txt        # Пример переменных окружения
├── INSTALL.md           # Эта инструкция
├── database/            # Модуль базы данных
│   ├── __init__.py
│   ├── models.py        # Модели БД
│   └── database.py      # Менеджер БД
└── services/            # Бизнес-логика
    ├── __init__.py
    ├── tenant_service.py      # Управление арендаторами
    ├── office_service.py      # Управление кабинетами
    ├── meter_service.py       # Управление счётчиками
    ├── reading_service.py     # Показания счётчиков
    ├── calculation_service.py # Расчёты
    └── report_service.py      # Отчёты
```

## Основные функции

### 1. Управление арендаторами
- Добавление/удаление арендаторов
- Привязка к кабинетам
- Установка суммы аренды

### 2. Управление кабинетами и счётчиками
- Создание кабинетов
- Добавление счётчиков (электричество, холодная/горячая вода)
- Настройка общих счётчиков

### 3. Внесение показаний
- Общие показания (домовые счётчики)
- Показания по арендаторам
- Автоматический расчёт потребления

### 4. Расчёты
- Автоматический расчёт коммунальных платежей
- Расчёт МОП (мест общего пользования)
- Учёт тарифов

### 5. Отчёты
- Excel отчёты с детализацией
- PDF отчёты
- Сводки по периодам

## Устранение неполадок

### Ошибка подключения к БД
- Проверьте настройки DATABASE_URL в .env
- Убедитесь, что PostgreSQL запущен
- Проверьте права доступа пользователя

### Ошибка Telegram Bot
- Проверьте правильность TELEGRAM_BOT_TOKEN
- Убедитесь, что бот не заблокирован
- Проверьте ADMIN_USER_ID

### Ошибки зависимостей
```bash
pip install --upgrade pip
pip install -r requirements.txt --force-reinstall
```

## Логирование

Логи сохраняются в файл `rental_bot.log` и выводятся в консоль.

Уровни логирования:
- DEBUG: Подробная отладочная информация
- INFO: Общая информация о работе
- WARNING: Предупреждения
- ERROR: Ошибки

## Поддержка

При возникновении проблем:
1. Проверьте логи в `rental_bot.log`
2. Убедитесь в правильности настроек
3. Проверьте подключение к интернету
4. Убедитесь в актуальности зависимостей 