"""
Настройка и управление базой данных
"""

from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
import asyncpg
import redis.asyncio as redis
from typing import AsyncGenerator
import logging

from .config import settings


# Синхронная база данных
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Асинхронная база данных
async_engine = create_async_engine(
    settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://"),
    echo=settings.DEBUG
)
AsyncSessionLocal = sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)

# Redis
redis_client = None


async def init_db():
    """Инициализация базы данных"""
    global redis_client
    
    # Инициализация Redis
    redis_client = redis.from_url(settings.REDIS_URL)
    
    # Проверка подключения к Redis
    try:
        await redis_client.ping()
        logging.info("Подключение к Redis установлено")
    except Exception as e:
        logging.error(f"Ошибка подключения к Redis: {e}")
        raise
    
    # Создание таблиц
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    logging.info("База данных инициализирована")


async def close_db():
    """Закрытие соединений с базой данных"""
    global redis_client
    
    if redis_client:
        await redis_client.close()
        logging.info("Соединение с Redis закрыто")
    
    await async_engine.dispose()
    logging.info("Соединения с базой данных закрыты")


async def get_redis() -> redis.Redis:
    """Получение клиента Redis"""
    return redis_client


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Получение сессии базы данных"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


class DatabaseManager:
    """Менеджер для работы с базой данных"""
    
    def __init__(self):
        self.engine = async_engine
        self.session_factory = AsyncSessionLocal
    
    async def execute_query(self, query: str, params: dict = None):
        """Выполнение SQL запроса"""
        async with AsyncSessionLocal() as session:
            result = await session.execute(query, params or {})
            await session.commit()
            return result
    
    async def get_connection(self):
        """Получение соединения с базой данных"""
        return await self.engine.begin()
    
    async def close(self):
        """Закрытие менеджера"""
        await self.engine.dispose()


# Глобальный экземпляр менеджера
db_manager = DatabaseManager()
