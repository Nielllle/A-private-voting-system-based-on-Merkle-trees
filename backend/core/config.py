"""
Конфигурация приложения
"""

from pydantic_settings import BaseSettings
from typing import List, Optional
import os


class Settings(BaseSettings):
    """Настройки приложения"""
    
    # Основные настройки
    APP_NAME: str = "Приватная система голосования"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Сервер
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # База данных
    DATABASE_URL: str = "postgresql://user:password@localhost/voting_db"
    REDIS_URL: str = "redis://localhost:6379"
    
    # Безопасность
    SECRET_KEY: str = "your-secret-key-here"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8080"]
    
    # Blockchain
    ETHEREUM_RPC_URL: str = "http://localhost:8545"
    CONTRACT_ADDRESS: Optional[str] = None
    PRIVATE_KEY: Optional[str] = None
    
    # Криптография
    MERKLE_TREE_HEIGHT: int = 20
    VOTE_COMMITMENT_SIZE: int = 32
    
    # Логирование
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/voting.log"
    
    # Файлы
    UPLOAD_DIR: str = "uploads"
    TEMP_DIR: str = "temp"
    
    # Настройки голосования
    VOTE_TIMEOUT_MINUTES: int = 60
    MAX_VOTERS: int = 10000
    MIN_VOTERS: int = 2
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Создание экземпляра настроек
settings = Settings()
