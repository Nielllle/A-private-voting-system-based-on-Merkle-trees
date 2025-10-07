"""
Конфигурация логирования
"""

import logging
import logging.config
import sys
from pathlib import Path
from rich.logging import RichHandler
from loguru import logger

from .config import settings


def setup_logging():
    """Настройка системы логирования"""
    
    # Создание директории для логов
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Удаление стандартного обработчика loguru
    logger.remove()
    
    # Добавление консольного обработчика с Rich
    logger.add(
        sys.stdout,
        level=settings.LOG_LEVEL,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
               "<level>{level: <8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
               "<level>{message}</level>",
        colorize=True,
        backtrace=True,
        diagnose=True
    )
    
    # Добавление файлового обработчика
    logger.add(
        settings.LOG_FILE,
        level=settings.LOG_LEVEL,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | "
               "{name}:{function}:{line} - {message}",
        rotation="100 MB",
        retention="30 days",
        compression="zip",
        backtrace=True,
        diagnose=True
    )
    
    # Настройка стандартного модуля logging
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            RichHandler(rich_tracebacks=True),
            logging.FileHandler(settings.LOG_FILE)
        ]
    )
    
    # Перехват логов других библиотек
    logging.getLogger("uvicorn").handlers = []
    logging.getLogger("fastapi").handlers = []
    
    logger.info("Система логирования настроена")


class VotingLogger:
    """Специализированный логгер для системы голосования"""
    
    def __init__(self, name: str):
        self.logger = logger.bind(component=name)
    
    def vote_cast(self, voter_id: str, vote_id: str, choice: str):
        """Логирование голоса"""
        self.logger.info(
            f"Голос отдан: voter_id={voter_id}, vote_id={vote_id}, choice={choice}"
        )
    
    def vote_verified(self, voter_id: str, vote_id: str, verified: bool):
        """Логирование верификации голоса"""
        self.logger.info(
            f"Голос верифицирован: voter_id={voter_id}, vote_id={vote_id}, verified={verified}"
        )
    
    def merkle_tree_created(self, tree_root: str, voters_count: int):
        """Логирование создания Merkle-дерева"""
        self.logger.info(
            f"Merkle-дерево создано: root={tree_root}, voters={voters_count}"
        )
    
    def security_event(self, event_type: str, details: str):
        """Логирование событий безопасности"""
        self.logger.warning(
            f"Событие безопасности: type={event_type}, details={details}"
        )
    
    def error(self, error: Exception, context: str = ""):
        """Логирование ошибок"""
        self.logger.error(
            f"Ошибка в {context}: {str(error)}", 
            exc_info=True
        )


# Создание экземпляров логгеров для разных компонентов
voting_logger = VotingLogger("voting")
merkle_logger = VotingLogger("merkle")
crypto_logger = VotingLogger("crypto")
blockchain_logger = VotingLogger("blockchain")
