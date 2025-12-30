"""
Zero Memory - без памяти (zero-shot)
"""
from typing import List, Dict, Optional
from .base import BaseMemory, Message


class ZeroMemory(BaseMemory):
    """Режим без памяти - только текущий запрос"""

    def __init__(self, user_id: int):
        super().__init__(user_id)

    async def add_message(self, role: str, content: str, message_id: Optional[int] = None) -> None:
        """Не сохраняем сообщения"""
        self.stats["messages_count"] += 1

    async def get_context(self) -> List[Dict[str, str]]:
        """Возвращаем пустой контекст"""
        return []

    async def clear(self) -> None:
        """Очистка не требуется"""
        self.stats = {
            "messages_count": 0,
            "tokens_used": 0,
            "memory_hits": 0,
            "memory_misses": 0,
        }

    async def reset(self) -> None:
        """Сброс не требуется"""
        await self.clear()

