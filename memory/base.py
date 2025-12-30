"""
Базовый класс для всех типов памяти
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime


@dataclass
class Message:
    """Структура сообщения"""
    role: str  # "user" или "assistant"
    content: str
    timestamp: datetime
    message_id: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "message_id": self.message_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        return cls(
            role=data["role"],
            content=data["content"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            message_id=data.get("message_id"),
        )


class BaseMemory(ABC):
    """Базовый класс для всех типов памяти"""

    def __init__(self, user_id: int):
        self.user_id = user_id
        self.stats = {
            "messages_count": 0,
            "tokens_used": 0,
            "memory_hits": 0,
            "memory_misses": 0,
        }

    @abstractmethod
    async def add_message(self, role: str, content: str, message_id: Optional[int] = None) -> None:
        """Добавить сообщение в память"""
        pass

    @abstractmethod
    async def get_context(self) -> List[Dict[str, str]]:
        """Получить контекст для LLM"""
        pass

    @abstractmethod
    async def clear(self) -> None:
        """Очистить всю память"""
        pass

    @abstractmethod
    async def reset(self) -> None:
        """Сбросить контекст (новый чат)"""
        pass

    def get_stats(self) -> Dict[str, Any]:
        """Получить статистику"""
        return self.stats.copy()

    def update_stats(self, **kwargs) -> None:
        """Обновить статистику"""
        self.stats.update(kwargs)

