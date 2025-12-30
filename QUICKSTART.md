# 🚀 Быстрый старт

## Минимальная настройка (только Zero и Short режимы)

1. **Установите зависимости:**
```bash
pip install aiogram==3.11.0 "openai>=1.12.0,<1.40.0" "httpx>=0.23.0,<0.26.0" python-dotenv==1.0.1
```

2. **Создайте `.env` файл:**
```env
BOT_TOKEN=your_telegram_bot_token
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4o-mini
OPENAI_BASE_URL=  # Опционально: для прокси или альтернативных API
```

3. **Запустите бота:**
```bash
python bot.py
```

## Полная настройка (все режимы)

### 1. Установите все зависимости:
```bash
pip install -r requirements.txt
```

### 2. Настройте PostgreSQL (для Long, Vector, Hybrid):
```bash
# Создайте базу данных
createdb llm_memory

# Или через psql:
psql -U postgres
CREATE DATABASE llm_memory;
```

### 3. Заполните `.env`:
```env
BOT_TOKEN=your_token
OPENAI_API_KEY=your_key
OPENAI_MODEL=gpt-4o-mini
OPENAI_BASE_URL=  # Опционально: для прокси или альтернативных API
POSTGRES_HOST=localhost
POSTGRES_DB=llm_memory
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
```

### 5. Запустите:
```bash
python bot.py
```

## Тестирование

1. Откройте Telegram и найдите вашего бота
2. Отправьте `/start`
3. Выберите режим памяти
4. Отправьте сообщение: "Привет! Меня зовут Иван, мне 25 лет"
5. Отправьте: "Сколько мне лет?"
6. Проверьте статистику: `/stats`
7. Запустите тест: `/test`

## Примеры команд

```
/start          - Главное меню
/switch         - Сменить режим
/stats           - Статистика
/test            - Автотест памяти
/clear           - Очистить память
/reset           - Сбросить контекст
/export          - Экспорт в CSV
/ping            - Проверка работы
```

## Устранение проблем

### Бот не отвечает
- Проверьте `BOT_TOKEN` в `.env`
- Убедитесь, что бот запущен
- Проверьте логи на ошибки

### Ошибки с базой данных
- Убедитесь, что PostgreSQL запущен
- Проверьте права доступа к БД
- Для режимов Zero и Short БД не требуется

### Ошибки с OpenAI
- Проверьте `OPENAI_API_KEY`
- Убедитесь, что у вас есть доступ к GPT-4o-mini
- Проверьте баланс API ключа

