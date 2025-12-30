# 🧠 LLM Memory Spectrum Bot

Полнофункциональный Telegram-бот на Python 3.12 для демонстрации всех типов памяти LLM с использованием aiogram 3.x и OpenAI GPT-4o-mini.

## 📋 Описание

Бот демонстрирует 5 различных режимов памяти для LLM:

| Режим | Описание | Хранение | Контекст |
|-------|----------|----------|----------|
| **Zero** | Без памяти (zero-shot) | ∅ | Только текущий запрос |
| **Short** | Краткосрочная (2-5 сообщений) | RAM (dict) | Последние 5 сообщений |
| **Long** | Долгосрочная (полная история) | PostgreSQL | Вся история user_id |
| **Vector** | Векторная (семантический поиск) | FAISS + PostgreSQL | Топ-5 релевантных воспоминаний |
| **Hybrid** | Гибрид (Short+Long+Vector) | All | Комбинация всех типов |

## 🚀 Установка

### 1. Клонирование репозитория

```bash
git clone https://github.com/rymareveg-cyber/LLM_Memory_Bots.git
cd LLM_Memory_Bots
```

### 2. Создание виртуального окружения

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows
```

### 3. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 4. Настройка конфигурации

Создайте файл `.env` на основе `env.example`:

```bash
# Windows
copy env.example .env

# Linux/Mac
cp env.example .env
```

Заполните необходимые переменные:

```env
# Telegram Bot Token (получите у @BotFather)
BOT_TOKEN=your_telegram_bot_token_here

# OpenAI API Key
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini
OPENAI_BASE_URL=  # Опционально: для прокси или альтернативных API

# PostgreSQL (требуется для Long, Vector и Hybrid режимов)
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=llm_memory
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres

# FAISS (для Vector режима)
FAISS_INDEX_PATH=./data/faiss_index
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# Настройки памяти
SHORT_MEMORY_SIZE=5
VECTOR_TOP_K=5

# Директория для статистики
STATS_DIR=./data/stats
```

### 5. Настройка базы данных (опционально)

Для режимов **Long**, **Vector** и **Hybrid** требуется PostgreSQL:

```bash
# Установка PostgreSQL (пример для Ubuntu)
sudo apt-get install postgresql postgresql-contrib

# Создание базы данных
sudo -u postgres psql
CREATE DATABASE llm_memory;
CREATE USER postgres WITH PASSWORD 'postgres';
GRANT ALL PRIVILEGES ON DATABASE llm_memory TO postgres;
```


## 🎮 Использование

### Запуск бота

```bash
# Через основной файл
python bot.py

# Или через run.py
python run.py
```

### Команды бота

| Команда | Описание |
|---------|----------|
| `/start` | Главное меню (5 кнопок режимов + /help) |
| `/switch` | Переключение между режимами памяти |
| `/clear` | ✅ Принудительная очистка ВСЕЙ памяти текущего режима |
| `/reset` | ✅ Сброс контекста LLM (новый чат, без истории) |
| `/flush` | ✅ Очистка краткосрочного контекста (Short/Hybrid) |
| `/stats` | Статистика: сообщений, токенов, точность памяти |
| `/test` | Автотест памяти (5 вопросов → метрики) |
| `/export` | Экспорт метрик в CSV |
| `/modes` | Список активных режимов + их статус |
| `/help` | Все команды + примеры |
| `/ping` | 🧪 Тест latency + память status |

## 📖 Примеры использования

### 1. Базовое использование

1. Запустите бота: `/start`
2. Выберите режим памяти через кнопки
3. Отправьте сообщение боту
4. Проверьте статистику: `/stats`

### 2. Тестирование памяти

```bash
# В боте:
/test
```

Бот автоматически:
- Добавит тестовые данные в память
- Запустит 5 тестовых вопросов
- Покажет метрики точности памяти

### 3. Экспорт статистики

```bash
# В боте:
/export
```

Статистика будет сохранена в `./data/stats/stats_<user_id>_<mode>_<timestamp>.csv`

## 🏗️ Архитектура проекта

```
LLM_Memory_Bots/
├── bot.py                 # Основной файл бота
├── run.py                 # Скрипт для запуска
├── config.py              # Конфигурация
├── requirements.txt       # Зависимости
├── env.example            # Пример файла .env
├── README.md              # Документация
├── QUICKSTART.md          # Быстрый старт
├── .gitignore            # Git ignore файл
├── memory/                # Модули памяти
│   ├── __init__.py
│   ├── base.py           # Базовый класс
│   ├── zero.py           # Zero Memory
│   ├── short.py          # Short Memory
│   ├── long.py           # Long Memory
│   ├── vector.py         # Vector Memory
│   └── hybrid.py         # Hybrid Memory
└── utils/                 # Утилиты
    ├── __init__.py
    ├── llm.py            # OpenAI клиент
    ├── stats.py          # Статистика
    └── test_memory.py    # Тестирование памяти
```

## 🔧 Технические детали

### Режимы памяти

#### Zero Memory
- Не сохраняет сообщения
- Каждый запрос обрабатывается независимо
- Минимальное использование ресурсов

#### Short Memory
- Хранит последние N сообщений в RAM
- Быстрый доступ
- Автоматическая очистка старых сообщений

#### Long Memory
- Полная история всех сообщений
- Хранилище: PostgreSQL
- Персистентность между сессиями

#### Vector Memory
- Семантический поиск по истории
- Использует FAISS для векторного поиска
- Sentence Transformers для эмбеддингов
- Возвращает топ-K релевантных сообщений

#### Hybrid Memory
- Комбинация всех типов памяти
- Приоритет: Short > Vector > Long
- Максимальная точность контекста

### Зависимости

- **aiogram 3.11.0** - Telegram Bot API
- **openai** (>=1.12.0,<1.40.0) - OpenAI GPT-4o-mini
- **httpx** (>=0.23.0,<0.26.0) - HTTP клиент для OpenAI
- **asyncpg** - PostgreSQL драйвер (опционально)
- **psycopg2-binary** - PostgreSQL драйвер (опционально)
- **faiss-cpu** - Векторный поиск
- **sentence-transformers** - Эмбеддинги для векторного поиска

## 🐛 Устранение неполадок

### Бот не запускается

1. Проверьте наличие `.env` файла
2. Убедитесь, что `BOT_TOKEN` и `OPENAI_API_KEY` установлены
3. Проверьте версию Python (требуется 3.12+)

### Ошибки с базой данных

- **PostgreSQL**: Убедитесь, что база данных создана и доступна

### Ошибки с FAISS

- Убедитесь, что директория `./data/faiss_index` существует
- Проверьте права доступа к файлам

## 📊 Статистика и метрики

Бот отслеживает:
- Количество сообщений
- Использованные токены
- Попадания/промахи памяти
- Точность поиска (для Vector режима)

## 🤝 Вклад

Приветствуются pull requests и issues!

## 📝 Лицензия

MIT License

## 👤 Автор

Создано для демонстрации различных типов памяти LLM в Telegram-боте.

---

**Примечание**: Для работы режимов Long, Vector и Hybrid требуется PostgreSQL, но базовые режимы (Zero, Short) работают без дополнительных зависимостей.

