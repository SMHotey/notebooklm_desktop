# utils/logger.py
import sys
import os
from pathlib import Path
from loguru import logger as loguru_logger

# Убедимся, что папка для логов существует
log_dir = Path.home() / ".notebooklm" / "logs"
log_dir.mkdir(parents=True, exist_ok=True)

# Удаляем стандартный вывод и добавляем свой формат
loguru_logger.remove()

# Логирование в консоль (цветное)
loguru_logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="DEBUG" if os.getenv("DEBUG") else "INFO",
    colorize=True
)

# Логирование в файл с ротацией
loguru_logger.add(
    log_dir / "notebooklm_{time:YYYY-MM-DD}.log",
    rotation="10 MB",
    retention="30 days",
    format="{time} | {level} | {name}:{function}:{line} - {message}",
    level="INFO",
    compression="gz"
)

# Логирование ошибок в отдельный файл
loguru_logger.add(
    log_dir / "errors_{time:YYYY-MM-DD}.log",
    rotation="10 MB",
    retention="30 days",
    format="{time} | {level} | {name}:{function}:{line} - {message}",
    level="ERROR",
    compression="gz"
)

def get_logger(name):
    return loguru_logger.bind(name=name)