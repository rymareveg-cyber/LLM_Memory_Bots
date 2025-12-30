"""
Telegram Bot: LLM Memory Spectrum
Демонстрация всех типов памяти LLM
"""
import asyncio
import time
from typing import Dict, Optional, Any
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, BotCommand
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

from memory import ZeroMemory, ShortMemory, LongMemory, VectorMemory, HybridMemory
from utils.llm import LLMClient
from utils.stats import format_stats, export_stats_to_csv
from utils.test_memory import run_memory_test, get_test_questions
import config


# Состояния FSM
class MemoryStates(StatesGroup):
    waiting_for_message = State()


# Инициализация
bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
llm_client = LLMClient()

# Хранилище памяти для каждого пользователя
user_memories: Dict[int, Dict[str, Any]] = {}

# Режимы памяти
MEMORY_MODES = {
    "zero": ("Zero", "Без памяти (zero-shot)"),
    "short": ("Short", "Краткосрочная (2-5 сообщений)"),
    "long": ("Long", "Долгосрочная (полная история)"),
    "vector": ("Vector", "Векторная (семантический поиск)"),
    "hybrid": ("Hybrid", "Гибрид (Short+Long+Vector)"),
}


def get_memory_mode(user_id: int) -> str:
    """Получить текущий режим памяти пользователя"""
    if user_id not in user_memories:
        user_memories[user_id] = {"mode": "zero", "memory": None}
    return user_memories[user_id]["mode"]


def get_memory(user_id: int):
    """Получить объект памяти пользователя"""
    if user_id not in user_memories:
        user_memories[user_id] = {"mode": "zero", "memory": None}

    mode = user_memories[user_id]["mode"]
    memory = user_memories[user_id]["memory"]

    # Создаем память если её нет или режим изменился
    if memory is None or user_memories[user_id].get("last_mode") != mode:
        if mode == "zero":
            memory = ZeroMemory(user_id)
        elif mode == "short":
            memory = ShortMemory(user_id)
        elif mode == "long":
            memory = LongMemory(user_id)
        elif mode == "vector":
            memory = VectorMemory(user_id)
        elif mode == "hybrid":
            memory = HybridMemory(user_id)

        user_memories[user_id]["memory"] = memory
        user_memories[user_id]["last_mode"] = mode

    return memory


def set_memory_mode(user_id: int, mode: str):
    """Установить режим памяти"""
    if user_id not in user_memories:
        user_memories[user_id] = {"mode": mode, "memory": None}
    else:
        # Закрываем старое соединение если есть
        old_memory = user_memories[user_id].get("memory")
        if old_memory and hasattr(old_memory, "close"):
            asyncio.create_task(old_memory.close())
        user_memories[user_id]["mode"] = mode
        user_memories[user_id]["memory"] = None


def get_mode_keyboard() -> InlineKeyboardMarkup:
    """Создать клавиатуру выбора режима"""
    buttons = []
    for mode_key, (mode_name, mode_desc) in MEMORY_MODES.items():
        buttons.append([
            InlineKeyboardButton(
                text=f"{mode_name} - {mode_desc}",
                callback_data=f"mode_{mode_key}"
            )
        ])
    buttons.append([InlineKeyboardButton(text="📊 Статистика", callback_data="stats")])
    buttons.append([InlineKeyboardButton(text="❓ Помощь", callback_data="help")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@dp.message(CommandStart())
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    user_id = message.from_user.id
    set_memory_mode(user_id, "zero")  # По умолчанию Zero

    text = (
        "🧠 **LLM Memory Spectrum Bot**\n\n"
        "Выберите режим памяти:\n\n"
        "• **Zero** - Без памяти (zero-shot)\n"
        "• **Short** - Краткосрочная (2-5 сообщений)\n"
        "• **Long** - Долгосрочная (полная история)\n"
        "• **Vector** - Векторная (семантический поиск)\n"
        "• **Hybrid** - Гибрид (Short+Long+Vector)\n\n"
        "Используйте /help для списка команд."
    )

    await message.answer(text, reply_markup=get_mode_keyboard(), parse_mode="Markdown")


@dp.callback_query(F.data.startswith("mode_"))
async def process_mode_selection(callback: CallbackQuery):
    """Обработчик выбора режима памяти"""
    mode = callback.data.split("_")[1]
    user_id = callback.from_user.id

    set_memory_mode(user_id, mode)
    mode_name, mode_desc = MEMORY_MODES[mode]

    # Загружаем контекст при переключении на режим с памятью
    context_info = ""
    if mode in ["long", "vector", "hybrid"]:
        memory = get_memory(user_id)
        try:
            if mode in ["vector", "hybrid"]:
                # Для векторного режима нужен query, используем пустую строку для проверки
                context = await memory.get_context("")
            else:
                context = await memory.get_context()
            
            if context:
                context_info = f"\n\n📚 **Загружено из памяти:** {len(context)} сообщений из предыдущих сессий."
            else:
                context_info = "\n\n📚 **Память:** История пуста, начинаем новый диалог."
        except Exception as e:
            context_info = f"\n\n⚠️ **Память:** Ошибка загрузки контекста: {str(e)}"

    await callback.message.edit_text(
        f"✅ Режим памяти изменен на: **{mode_name}**\n\n"
        f"Описание: {mode_desc}{context_info}\n\n"
        f"Теперь вы можете отправлять сообщения боту.",
        parse_mode="Markdown"
    )
    await callback.answer(f"Режим: {mode_name}")


@dp.message(Command("switch"))
async def cmd_switch(message: Message):
    """Обработчик команды /switch"""
    user_id = message.from_user.id
    current_mode = get_memory_mode(user_id)
    
    # Показываем текущий режим и информацию о контексте
    memory = get_memory(user_id)
    context_info = ""
    if current_mode in ["long", "vector", "hybrid"]:
        try:
            if current_mode in ["vector", "hybrid"]:
                context = await memory.get_context("")
            else:
                context = await memory.get_context()
            
            if context:
                context_info = f"\n\n📚 Текущая память: {len(context)} сообщений."
        except Exception:
            context_info = "\n\n⚠️ Ошибка загрузки памяти."
    
    await message.answer(
        f"Выберите режим памяти:\n\n"
        f"Текущий режим: **{MEMORY_MODES[current_mode][0]}**{context_info}",
        reply_markup=get_mode_keyboard(),
        parse_mode="Markdown"
    )


@dp.message(Command("clear"))
async def cmd_clear(message: Message):
    """Обработчик команды /clear - очистка всей памяти"""
    user_id = message.from_user.id
    memory = get_memory(user_id)
    mode = get_memory_mode(user_id)

    await memory.clear()
    await message.answer(f"✅ Вся память режима **{MEMORY_MODES[mode][0]}** очищена!", parse_mode="Markdown")


@dp.message(Command("reset"))
async def cmd_reset(message: Message):
    """Обработчик команды /reset - сброс контекста"""
    user_id = message.from_user.id
    memory = get_memory(user_id)
    mode = get_memory_mode(user_id)

    await memory.reset()
    await message.answer(f"✅ Контекст LLM сброшен (новый чат) для режима **{MEMORY_MODES[mode][0]}**!", parse_mode="Markdown")


@dp.message(Command("flush"))
async def cmd_flush(message: Message):
    """Обработчик команды /flush - очистка краткосрочного контекста"""
    user_id = message.from_user.id
    memory = get_memory(user_id)
    mode = get_memory_mode(user_id)

    if hasattr(memory, "flush"):
        await memory.flush()
        await message.answer(f"✅ Краткосрочный контекст очищен для режима **{MEMORY_MODES[mode][0]}**!", parse_mode="Markdown")
    else:
        await message.answer("⚠️ Эта команда доступна только для режимов Short и Hybrid.")


@dp.message(Command("stats"))
async def cmd_stats(message: Message):
    """Обработчик команды /stats - статистика"""
    user_id = message.from_user.id
    memory = get_memory(user_id)
    mode = get_memory_mode(user_id)
    mode_name, mode_desc = MEMORY_MODES[mode]

    stats = memory.get_stats()
    stats_text = format_stats(stats)

    text = (
        f"📊 **Статистика памяти**\n\n"
        f"Режим: **{mode_name}** ({mode_desc})\n\n"
        f"{stats_text}"
    )

    await message.answer(text, parse_mode="Markdown")


@dp.message(Command("test"))
async def cmd_test(message: Message):
    """Обработчик команды /test - автотест памяти"""
    user_id = message.from_user.id
    memory = get_memory(user_id)
    mode = get_memory_mode(user_id)

    await message.answer("🧪 Запуск автотеста памяти...")

    # Добавляем тестовые данные
    test_data = [
        ("user", "Мой любимый цвет - синий"),
        ("user", "Мне 25 лет"),
        ("user", "Я живу в Москве"),
        ("user", "Я программист"),
        ("user", "Я люблю читать книги"),
    ]

    for role, content in test_data:
        await memory.add_message(role, content)

    # Запускаем тест
    test_questions = get_test_questions()
    results = await run_memory_test(memory, test_questions)

    text = (
        f"🧪 **Результаты автотеста**\n\n"
        f"Режим: **{MEMORY_MODES[mode][0]}**\n\n"
        f"Всего вопросов: {results['total_questions']}\n"
        f"Память найдена: {results['memory_hits']}\n"
        f"Память не найдена: {results['memory_misses']}\n"
        f"Точность: {results['accuracy']:.2%}\n\n"
        f"Детали:\n"
    )

    for detail in results["details"]:
        status = "✅" if detail["context_found"] else "❌"
        text += f"{status} {detail['question']} (контекст: {detail['context_size']})\n"

    await message.answer(text, parse_mode="Markdown")


@dp.message(Command("export"))
async def cmd_export(message: Message):
    """Обработчик команды /export - экспорт метрик"""
    user_id = message.from_user.id
    memory = get_memory(user_id)
    mode = get_memory_mode(user_id)

    stats = memory.get_stats()
    filename = await export_stats_to_csv(user_id, stats, mode)

    await message.answer(f"✅ Статистика экспортирована в файл:\n`{filename}`", parse_mode="Markdown")


@dp.message(Command("modes"))
async def cmd_modes(message: Message):
    """Обработчик команды /modes - список режимов"""
    user_id = message.from_user.id
    current_mode = get_memory_mode(user_id)

    text = "📋 **Активные режимы памяти:**\n\n"
    for mode_key, (mode_name, mode_desc) in MEMORY_MODES.items():
        status = "✅" if mode_key == current_mode else "⚪"
        text += f"{status} **{mode_name}** - {mode_desc}\n"

    await message.answer(text, parse_mode="Markdown")


@dp.message(Command("help"))
async def cmd_help(message: Message):
    """Обработчик команды /help"""
    text = (
        "📖 **Список команд:**\n\n"
        "/start - Главное меню (выбор режима памяти)\n"
        "/switch - Переключение между режимами памяти\n"
        "/clear - Принудительная очистка ВСЕЙ памяти текущего режима\n"
        "/reset - Сброс контекста LLM (новый чат, без истории)\n"
        "/flush - Очистка краткосрочного контекста (Short/Hybrid)\n"
        "/stats - Статистика: сообщений, токенов, точность памяти\n"
        "/test - Автотест памяти (5 вопросов → метрики)\n"
        "/export - Экспорт метрик в CSV\n"
        "/modes - Список активных режимов + их статус\n"
        "/help - Все команды + примеры\n"
        "/ping - Тест latency + память status\n\n"
        "**Примеры использования:**\n"
        "1. Выберите режим через /start\n"
        "2. Отправьте сообщение боту\n"
        "3. Проверьте статистику через /stats\n"
        "4. Протестируйте память через /test"
    )

    await message.answer(text, parse_mode="Markdown")


@dp.message(Command("ping"))
async def cmd_ping(message: Message):
    """Обработчик команды /ping - тест latency"""
    user_id = message.from_user.id
    memory = get_memory(user_id)
    mode = get_memory_mode(user_id)

    start_time = time.time()
    stats = memory.get_stats()
    latency = (time.time() - start_time) * 1000  # в миллисекундах

    text = (
        f"🏓 **Ping Test**\n\n"
        f"Latency: {latency:.2f} ms\n"
        f"Режим памяти: **{MEMORY_MODES[mode][0]}**\n"
        f"Статус: ✅ Активна\n"
        f"Сообщений: {stats.get('messages_count', 0)}"
    )

    await message.answer(text, parse_mode="Markdown")


@dp.callback_query(F.data == "stats")
async def callback_stats(callback: CallbackQuery):
    """Обработчик callback для статистики"""
    user_id = callback.from_user.id
    memory = get_memory(user_id)
    mode = get_memory_mode(user_id)
    mode_name, mode_desc = MEMORY_MODES[mode]

    stats = memory.get_stats()
    stats_text = format_stats(stats)

    text = (
        f"📊 **Статистика памяти**\n\n"
        f"Режим: **{mode_name}** ({mode_desc})\n\n"
        f"{stats_text}"
    )

    await callback.message.answer(text, parse_mode="Markdown")
    await callback.answer()


@dp.callback_query(F.data == "help")
async def callback_help(callback: CallbackQuery):
    """Обработчик callback для помощи"""
    await cmd_help(callback.message)
    await callback.answer()


@dp.message()
async def process_message(message: Message):
    """Обработчик обычных сообщений"""
    user_id = message.from_user.id
    user_text = message.text

    if not user_text:
        await message.answer("Пожалуйста, отправьте текстовое сообщение.")
        return

    memory = get_memory(user_id)
    mode = get_memory_mode(user_id)

    # Добавляем сообщение пользователя в память
    await memory.add_message("user", user_text, message.message_id)

    # Получаем контекст
    if mode in ["vector", "hybrid"]:
        context = await memory.get_context(user_text)
    else:
        context = await memory.get_context()

    # Обновляем статистику использования памяти
    if context:
        memory.update_stats(memory_hits=memory.stats.get("memory_hits", 0) + 1)
    else:
        memory.update_stats(memory_misses=memory.stats.get("memory_misses", 0) + 1)

    # Формируем системный промпт с информацией о загруженном контексте
    context_summary = ""
    if context:
        context_summary = f" В памяти сохранено {len(context)} сообщений из предыдущих сессий. Используй этот контекст для более точных и персонализированных ответов."
    
    system_prompt = (
        f"Ты полезный AI-ассистент. "
        f"Текущий режим памяти: {MEMORY_MODES[mode][0]}.{context_summary}"
    )

    response, tokens_used = await llm_client.generate_response(
        user_text, context, system_prompt
    )

    # Добавляем ответ в память
    await memory.add_message("assistant", response)

    # Обновляем статистику токенов
    memory.update_stats(tokens_used=memory.stats.get("tokens_used", 0) + tokens_used)

    await message.answer(response)


async def set_bot_commands():
    """Установить команды бота для меню"""
    commands = [
        BotCommand(command="start", description="Главное меню (выбор режима памяти)"),
        BotCommand(command="switch", description="Переключение между режимами памяти"),
        BotCommand(command="clear", description="Очистка ВСЕЙ памяти текущего режима"),
        BotCommand(command="reset", description="Сброс контекста LLM (новый чат)"),
        BotCommand(command="flush", description="Очистка краткосрочного контекста"),
        BotCommand(command="stats", description="Статистика: сообщений, токенов, точность"),
        BotCommand(command="test", description="Автотест памяти (5 вопросов → метрики)"),
        BotCommand(command="export", description="Экспорт метрик в CSV"),
        BotCommand(command="modes", description="Список активных режимов + их статус"),
        BotCommand(command="help", description="Все команды + примеры"),
        BotCommand(command="ping", description="Тест latency + память status"),
    ]
    await bot.set_my_commands(commands)
    print("✅ Команды бота зарегистрированы")


async def on_startup():
    """Функция запуска при старте бота"""
    print("🤖 Запуск LLM Memory Spectrum Bot...")
    print(f"📊 Режимы памяти: {', '.join(MEMORY_MODES.keys())}")
    
    # Проверка конфигурации
    if not config.BOT_TOKEN:
        print("❌ Ошибка: BOT_TOKEN не установлен!")
        return False
    
    if not config.OPENAI_API_KEY:
        print("❌ Ошибка: OPENAI_API_KEY не установлен!")
        print("   Установите ключ в файле .env")
        return False
    
    # Проверка формата API ключа
    if not config.OPENAI_API_KEY.startswith("sk-"):
        print("⚠️ Предупреждение: OPENAI_API_KEY не начинается с 'sk-'")
        print("   Убедитесь, что ключ указан правильно")
    
    # Регистрация команд бота
    try:
        await set_bot_commands()
    except Exception as e:
        print(f"⚠️ Ошибка регистрации команд: {e}")
    
    # Проверка подключения к PostgreSQL (для режимов с БД)
    print("🔍 Проверка подключения к PostgreSQL...")
    try:
        import asyncpg
        test_pool = await asyncpg.create_pool(
            host=config.POSTGRES_HOST,
            port=config.POSTGRES_PORT,
            database=config.POSTGRES_DB,
            user=config.POSTGRES_USER,
            password=config.POSTGRES_PASSWORD,
        )
        await test_pool.close()
        print("✅ PostgreSQL подключение успешно")
    except ImportError:
        print("⚠️ asyncpg не установлен. Установите: pip install asyncpg")
        print("   Режимы Zero и Short будут работать, Long/Vector/Hybrid - нет")
    except Exception as e:
        print(f"⚠️ PostgreSQL недоступен: {e}")
        print("   Режимы Zero и Short будут работать, Long/Vector/Hybrid - нет")
    
    print("✅ Бот готов к работе!")
    return True


async def main():
    """Главная функция"""
    if await on_startup():
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

