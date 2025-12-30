"""
Short Memory - краткосрочная память (RAM, последние N сообщений)
"""
from typing import List, Dict, Optional
from datetime import datetime
from .base import BaseMemory, Message
import config


class ShortMemory(BaseMemory):
    """Краткосрочная память в RAM (последние N сообщений)"""

    def __init__(self, user_id: int):
        super().__init__(user_id)
        self.messages: List[Message] = []
        self.max_size = config.SHORT_MEMORY_SIZE

    async def add_message(self, role: str, content: str, message_id: Optional[int] = None) -> None:
        """Добавить сообщение в краткосрочную память"""
        message = Message(
            role=role,
            content=content,
            timestamp=datetime.now(),
            message_id=message_id,
        )
        self.messages.append(message)
        
        # Ограничиваем размер памяти
        if len(self.messages) > self.max_size * 2:  # *2 потому что user + assistant пары
            self.messages = self.messages[-self.max_size * 2:]
        
        self.stats["messages_count"] += 1

    async def get_context(self) -> List[Dict[str, str]]:
        """Получить последние N сообщений"""
        context = []
        for msg in self.messages[-self.max_size * 2:]:  # Последние N пар
            context.append({"role": msg.role, "content": msg.content})
        return context

    async def clear(self) -> None:
        """Очистить всю краткосрочную память"""
        self.messages = []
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
        """Очистить краткосрочный контекст (alias для clear)"""
        await self.clear()

