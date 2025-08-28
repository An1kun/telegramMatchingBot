# import logging
# # import bot.core.config
# from bot.core.config import LOGGING_LEVEL, LOG_TO_FILE, LOG_PATH
# logging.getLogger()
# logger_args = dict(
#     encoding='utf-8',
#     level=LOGGING_LEVEL,
#     format='[%(asctime)s] %(levelname)s: %(message)s',  # Формат сообщения
#     datefmt='%Y-%m-%d %H:%M:%S'  # Формат времени
# )
# if LOG_TO_FILE:
#     logger_args.update(filename=LOG_PATH, filemode='a')
# logging.basicConfig(**logger_args)  # type: ignore


import logging
from logging.handlers import RotatingFileHandler
import logging.handlers
from pathlib import Path

from core.log_config import LOGGING_LEVEL


def setup_logger(name: str = "telegram_bot", log_file: str = "bot.log") \
-> logging.Logger:
    '''
    Sets up logger for an application
    
    Args:
        name (str): Logger name.
        log_file (str): log file name.
    
    Returns:
        logging.Logger: ready logger.
    '''
    aiogram_logger = logging.getLogger('aiogram')
    aiogram_logger.setLevel(logging.INFO)
    logger = logging.getLogger(name)
    logger.setLevel(LOGGING_LEVEL)

    if not logger.handlers:
        log_format = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(module)s:%(lineno)d - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(log_format)
        logger.addHandler(console_handler)

        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        file_handler = RotatingFileHandler(
            log_dir / log_file,
            maxBytes=3 * 1024 * 1024,  # 3 МиБ
            backupCount=3,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(log_format)
        logger.addHandler(file_handler)

        aiogram_logger.addHandler(console_handler)
        aiogram_logger.addHandler(file_handler)
    if not aiogram_logger.hasHandlers():
        pass

    return logger


logger = setup_logger()
