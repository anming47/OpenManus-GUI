import sys
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

try:
    from loguru import logger as _logger
    LOGURU_AVAILABLE = True
except ImportError:
    _logger = None
    LOGURU_AVAILABLE = False

from app.config import PROJECT_ROOT


_print_level = "INFO"


def _setup_standard_logger(print_level="INFO", logfile_level="DEBUG", name: Optional[str] = None):
    """使用标准 logging 模块设置日志"""
    logger = logging.getLogger("OpenManus")
    
    current_date = datetime.now()
    formatted_date = current_date.strftime("%Y%m%d%H%M%S")
    log_name = f"{name}_{formatted_date}" if name else formatted_date
    
    log_dir = PROJECT_ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / f"{log_name}.log"
    
    logger.setLevel(getattr(logging, print_level))
    
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(getattr(logging, print_level))
    console_formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s:%(funcName)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(getattr(logging, logfile_level))
    file_formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s:%(funcName)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
    
    return logger


def define_log_level(print_level="INFO", logfile_level="DEBUG", name: str = None):
    """将日志级别调整到指定级别"""
    global _print_level
    _print_level = print_level

    current_date = datetime.now()
    formatted_date = current_date.strftime("%Y%m%d%H%M%S")
    log_name = (
        f"{name}_{formatted_date}" if name else formatted_date
    )

    if LOGURU_AVAILABLE:
        _logger.remove()
        _logger.add(sys.stderr, level=print_level)
        
        log_dir = PROJECT_ROOT / "logs"
        log_dir.mkdir(exist_ok=True)
        _logger.add(PROJECT_ROOT / f"logs/{log_name}.log", level=logfile_level)
        return _logger
    else:
        print(f"Warning: loguru not available, using standard logging")
        return _setup_standard_logger(print_level, logfile_level, name)


logger = define_log_level()


if __name__ == "__main__":
    logger.info("Starting application")
    logger.debug("Debug message")
    logger.warning("Warning message")
    logger.error("Error message")
    logger.critical("Critical message")

    try:
        raise ValueError("Test error")
    except Exception as e:
        logger.exception(f"An error occurred: {e}")
