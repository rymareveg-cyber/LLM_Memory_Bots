"""
Конфигурация бота LLM Memory Spectrum
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Bot
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", None)  # Опционально, для использования прокси или альтернативных API

# PostgreSQL (для Long, Vector и Hybrid памяти)
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
POSTGRES_DB = os.getenv("POSTGRES_DB", "llm_memory")
POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")

# FAISS (для Vector памяти)
FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", "./data/faiss_index")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

# Настройки памяти
SHORT_MEMORY_SIZE = int(os.getenv("SHORT_MEMORY_SIZE", "5"))
VECTOR_TOP_K = int(os.getenv("VECTOR_TOP_K", "5"))

# Статистика
STATS_DIR = os.getenv("STATS_DIR", "./data/stats")

