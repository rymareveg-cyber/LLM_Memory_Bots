"""
Long Memory - долгосрочная память (PostgreSQL, полная история)
"""
from typing import List, Dict, Optional
from datetime import datetime
from .base import BaseMemory, Message
import config

# Отложенный импорт asyncpg для работы без PostgreSQL
try:
    import asyncpg
    ASYNCPG_AVAILABLE = True
except ImportError:
    ASYNCPG_AVAILABLE = False
    asyncpg = None


class LongMemory(BaseMemory):
    """Долгосрочная память в PostgreSQL (полная история)"""

    def __init__(self, user_id: int):
        super().__init__(user_id)
        self.pg_pool = None  # Optional[asyncpg.Pool], но asyncpg может быть недоступен

    async def _init_postgres(self) -> bool:
        """Инициализация PostgreSQL и создание таблиц если их нет"""
        if not ASYNCPG_AVAILABLE:
            print("⚠️ asyncpg не установлен. Установите: pip install asyncpg")
            return False
        
        try:
            if self.pg_pool is None:
                self.pg_pool = await asyncpg.create_pool(
                    host=config.POSTGRES_HOST,
                    port=config.POSTGRES_PORT,
                    database=config.POSTGRES_DB,
                    user=config.POSTGRES_USER,
                    password=config.POSTGRES_PASSWORD,
                )
                # Создаем таблицу если не существует
                await self._ensure_tables_exist()
            return True
        except Exception as e:
            print(f"Ошибка инициализации PostgreSQL: {e}")
            return False

    async def _ensure_tables_exist(self) -> None:
        """Убедиться, что таблицы существуют, создать если нет"""
        async with self.pg_pool.acquire() as conn:
            # Создаем таблицу messages если не существует
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    role VARCHAR(20) NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    message_id BIGINT
                )
            """)
            # Создаем индекс если не существует
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_user_timestamp 
                ON messages (user_id, timestamp)
            """)

    async def add_message(self, role: str, content: str, message_id: Optional[int] = None) -> None:
        """Добавить сообщение в долгосрочную память"""
        if not await self._init_postgres():
            return  # PostgreSQL недоступен

        async with self.pg_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO messages (user_id, role, content, timestamp, message_id)
                VALUES ($1, $2, $3, $4, $5)
            """, self.user_id, role, content, datetime.now(), message_id)

        self.stats["messages_count"] += 1

    async def get_context(self) -> List[Dict[str, str]]:
        """Получить всю историю сообщений"""
        if not await self._init_postgres():
            return []

        context = []
        async with self.pg_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT role, content FROM messages
                WHERE user_id = $1
                ORDER BY timestamp ASC
            """, self.user_id)
            for row in rows:
                context.append({"role": row["role"], "content": row["content"]})

        return context

    async def clear(self) -> None:
        """Очистить всю долгосрочную память"""
        if not await self._init_postgres():
            return

        async with self.pg_pool.acquire() as conn:
            await conn.execute("DELETE FROM messages WHERE user_id = $1", self.user_id)

        self.stats = {
            "messages_count": 0,
            "tokens_used": 0,
            "memory_hits": 0,
            "memory_misses": 0,
        }

    async def reset(self) -> None:
        """Сбросить контекст (новый чат)"""
        await self.clear()

    async def close(self) -> None:
        """Закрыть соединения"""
        if self.pg_pool:
            await self.pg_pool.close()

