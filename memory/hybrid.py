"""
Hybrid Memory - гибридная память (Short + Long + Vector)
"""
from typing import List, Dict, Optional
from .base import BaseMemory
from .short import ShortMemory
from .long import LongMemory
from .vector import VectorMemory


class HybridMemory(BaseMemory):
    """Гибридная память - комбинация всех типов"""

    def __init__(self, user_id: int):
        super().__init__(user_id)
        self.short_memory = ShortMemory(user_id)
        self.long_memory = LongMemory(user_id)
        self.vector_memory = VectorMemory(user_id)

    async def add_message(self, role: str, content: str, message_id: Optional[int] = None) -> None:
        """Добавить сообщение во все типы памяти"""
        await self.short_memory.add_message(role, content, message_id)
        await self.long_memory.add_message(role, content, message_id)
        await self.vector_memory.add_message(role, content, message_id)
        self.stats["messages_count"] += 1

    async def get_context(self, query: str) -> List[Dict[str, str]]:
        """Получить контекст из всех типов памяти"""
        # Получаем контексты из всех источников
        short_ctx = await self.short_memory.get_context()
        long_ctx = await self.long_memory.get_context()
        vector_ctx = await self.vector_memory.get_context(query)

        # Объединяем контексты (приоритет: short > vector > long)
        # Убираем дубликаты, сохраняя порядок
        seen = set()
        context = []

        # Сначала добавляем краткосрочную память
        for msg in short_ctx:
            key = (msg["role"], msg["content"])
            if key not in seen:
                seen.add(key)
                context.append(msg)

        # Затем векторную (релевантные)
        for msg in vector_ctx:
            key = (msg["role"], msg["content"])
            if key not in seen:
                seen.add(key)
                context.append(msg)

        # И наконец долгосрочную (полная история, но без дубликатов)
        for msg in long_ctx:
            key = (msg["role"], msg["content"])
            if key not in seen:
                seen.add(key)
                context.append(msg)

        return context

    async def clear(self) -> None:
        """Очистить всю память всех типов"""
        await self.short_memory.clear()
        await self.long_memory.clear()
        await self.vector_memory.clear()
        self.stats = {
            "messages_count": 0,
            "tokens_used": 0,
            "memory_hits": 0,
            "memory_misses": 0,
        }

    async def reset(self) -> None:
        """Сбросить контекст (новый чат)"""
        await self.clear()

    async def flush(self) -> None:
        """Очистить краткосрочный контекст"""
        await self.short_memory.flush()

    def get_stats(self) -> Dict:
        """Получить объединенную статистику"""
        stats = self.stats.copy()
        short_stats = self.short_memory.get_stats()
        long_stats = self.long_memory.get_stats()
        vector_stats = self.vector_memory.get_stats()

        stats["short"] = short_stats
        stats["long"] = long_stats
        stats["vector"] = vector_stats

        return stats

    async def close(self) -> None:
        """Закрыть все соединения"""
        await self.long_memory.close()
        await self.vector_memory.close()

