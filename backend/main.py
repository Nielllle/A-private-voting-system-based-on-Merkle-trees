"""
Основной файл запуска FastAPI приложения для системы приватного голосования
"""

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn
import logging

from api.routes import voting, admin, auth, verification
from core.database import init_db, close_db
from core.config import settings
from core.logging_config import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Управление жизненным циклом приложения"""
    # Запуск
    setup_logging()
    await init_db()
    logging.info("Приложение запущено")
    
    yield
    
    # Остановка
    await close_db()
    logging.info("Приложение остановлено")


# Создание FastAPI приложения
app = FastAPI(
    title="Приватная система голосования",
    description="Система приватного голосования на основе Merkle-деревьев",
    version="1.0.0",
    lifespan=lifespan
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключение роутов
app.include_router(auth.router, prefix="/api/auth", tags=["Аутентификация"])
app.include_router(admin.router, prefix="/api/admin", tags=["Администрирование"])
app.include_router(voting.router, prefix="/api/voting", tags=["Голосование"])
app.include_router(verification.router, prefix="/api/verification", tags=["Верификация"])


@app.get("/")
async def root():
    """Корневой эндпоинт"""
    return {
        "message": "Добро пожаловать в систему приватного голосования",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Проверка состояния системы"""
    return {
        "status": "healthy",
        "timestamp": "2024-01-01T00:00:00Z"
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
