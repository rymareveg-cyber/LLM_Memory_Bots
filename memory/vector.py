"""
Vector Memory - векторная память (FAISS + PostgreSQL, семантический поиск)
"""
from typing import List, Dict, Optional
from datetime import datetime
from .base import BaseMemory, Message
import config
import os

# Отложенный импорт numpy
try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False
    np = None

# Отложенный импорт faiss
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    faiss = None

# Отложенный импорт asyncpg для работы без PostgreSQL
try:
    import asyncpg
    ASYNCPG_AVAILABLE = True
except ImportError:
    ASYNCPG_AVAILABLE = False
    asyncpg = None

# Отложенный импорт SentenceTransformer
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    SentenceTransformer = None


class VectorMemory(BaseMemory):
    """Векторная память с семантическим поиском (FAISS + PostgreSQL)"""

    def __init__(self, user_id: int):
        super().__init__(user_id)
        self.embedding_model = None  # Optional[SentenceTransformer], но может быть недоступен
        self.faiss_index = None  # Optional[faiss.Index]
        self.pg_pool = None  # Optional[asyncpg.Pool], но asyncpg может быть недоступен
        self.embedding_dim = 384  # all-MiniLM-L6-v2 dimension
        self.top_k = config.VECTOR_TOP_K

    async def _init_embedding_model(self) -> None:
        """Инициализация модели эмбеддингов"""
        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            raise ImportError("sentence-transformers не установлен. Установите: pip install sentence-transformers")
        
        if self.embedding_model is None:
            self.embedding_model = SentenceTransformer(config.EMBEDDING_MODEL)

    async def _init_faiss(self) -> None:
        """Инициализация FAISS индекса"""
        if not FAISS_AVAILABLE:
            raise ImportError("faiss-cpu не установлен. Установите: pip install faiss-cpu")
        
        if self.faiss_index is None:
            os.makedirs(os.path.dirname(config.FAISS_INDEX_PATH), exist_ok=True)
            index_path = f"{config.FAISS_INDEX_PATH}_{self.user_id}.index"
            
            if os.path.exists(index_path):
                self.faiss_index = faiss.read_index(index_path)
            else:
                self.faiss_index = faiss.IndexFlatL2(self.embedding_dim)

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
            # Создаем таблицу vector_messages если не существует
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS vector_messages (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    role VARCHAR(20) NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    message_id BIGINT,
                    vector_id INTEGER NOT NULL
                )
            """)
            # Создаем индекс если не существует
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_user_vector 
                ON vector_messages (user_id, vector_id)
            """)

    async def add_message(self, role: str, content: str, message_id: Optional[int] = None) -> None:
        """Добавить сообщение в векторную память"""
        if not await self._init_postgres():
            return
        
        if not NUMPY_AVAILABLE:
            print("⚠️ numpy не установлен. Установите: pip install numpy")
            return

        await self._init_embedding_model()
        await self._init_faiss()

        # Создаем эмбеддинг
        embedding = self.embedding_model.encode([content])[0]
        embedding = embedding.astype('float32').reshape(1, -1)

        # Добавляем в FAISS
        vector_id = self.faiss_index.ntotal
        self.faiss_index.add(embedding)

        # Сохраняем в PostgreSQL
        async with self.pg_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO vector_messages (user_id, role, content, timestamp, message_id, vector_id)
                VALUES ($1, $2, $3, $4, $5, $6)
            """, self.user_id, role, content, datetime.now(), message_id, vector_id)

        # Сохраняем индекс
        index_path = f"{config.FAISS_INDEX_PATH}_{self.user_id}.index"
        faiss.write_index(self.faiss_index, index_path)

        self.stats["messages_count"] += 1

    async def get_context(self, query: str) -> List[Dict[str, str]]:
        """Получить топ-K релевантных сообщений по семантическому поиску"""
        if not await self._init_postgres():
            return []

        if self.faiss_index is None or self.faiss_index.ntotal == 0:
            return []

        await self._init_embedding_model()
        await self._init_faiss()

        # Создаем эмбеддинг запроса
        query_embedding = self.embedding_model.encode([query])[0]
        query_embedding = query_embedding.astype('float32').reshape(1, -1)

        # Поиск в FAISS
        k = min(self.top_k, self.faiss_index.ntotal)
        distances, indices = self.faiss_index.search(query_embedding, k)

        # Получаем сообщения из PostgreSQL
        context = []
        if len(indices[0]) > 0:
            async with self.pg_pool.acquire() as conn:
                # Получаем все vector_id одним запросом
                vector_ids = [int(vid) for vid in indices[0] if vid >= 0]
                if vector_ids:
                    rows = await conn.fetch("""
                        SELECT DISTINCT ON (vector_id) role, content 
                        FROM vector_messages
                        WHERE user_id = $1 AND vector_id = ANY($2::int[])
                        ORDER BY vector_id, timestamp DESC
                    """, self.user_id, vector_ids)
                    for row in rows:
                        context.append({"role": row["role"], "content": row["content"]})

        return context

    async def clear(self) -> None:
        """Очистить всю векторную память"""
        if not await self._init_postgres():
            return

        # Удаляем из PostgreSQL
        async with self.pg_pool.acquire() as conn:
            await conn.execute("DELETE FROM vector_messages WHERE user_id = $1", self.user_id)

        # Удаляем FAISS индекс
        index_path = f"{config.FAISS_INDEX_PATH}_{self.user_id}.index"
        if os.path.exists(index_path):
            os.remove(index_path)

        # Создаем новый пустой индекс
        self.faiss_index = faiss.IndexFlatL2(self.embedding_dim)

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

