"""Logging configuration for the negotiation system."""

import logging
import sys
import inspect
from datetime import datetime
from pathlib import Path
from logging.handlers import RotatingFileHandler


def setup_logging(log_dir: str = "logs", log_level: str = "DEBUG"):
    """Set up file-based logging with rotation.
    
    Args:
        log_dir: Directory to store log files
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
    """
    # Create logs directory if it doesn't exist
    log_path = Path(log_dir)
    log_path.mkdir(exist_ok=True)
    
    # Create log filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_path / f"negotiation_{timestamp}.log"
    
    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # File handler with rotation (10MB max, keep 5 backups)
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)
    
    # Console handler (stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    
    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # Add handlers
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    logger.info(f"Logging initialized. Log file: {log_file}")
    return log_file


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance.
    
    Args:
        name: Logger name (usually __name__)
        
    Returns:
        Logger instance
    """
    return logging.getLogger(name)


def setup_llm_logging(log_dir: str = "logs"):
    """Set up separate logging for LLM interactions.
    
    Args:
        log_dir: Directory to store log files
        
    Returns:
        Path to LLM log file
    """
    log_path = Path(log_dir)
    log_path.mkdir(exist_ok=True)
    
    # Create LLM-specific log file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    llm_log_file = log_path / f"llm_calls_{timestamp}.log"
    
    # Create LLM logger
    llm_logger = logging.getLogger("llm_calls")
    llm_logger.setLevel(logging.DEBUG)
    llm_logger.propagate = False  # Don't propagate to root logger
    
    # Remove existing handlers
    llm_logger.handlers.clear()
    
    # File handler for LLM calls
    llm_handler = RotatingFileHandler(
        llm_log_file,
        maxBytes=50 * 1024 * 1024,  # 50MB
        backupCount=10,
        encoding='utf-8'
    )
    llm_handler.setLevel(logging.DEBUG)
    
    # Detailed formatter for LLM logs
    llm_formatter = logging.Formatter(
        '%(asctime)s - [%(caller_file)s:%(caller_function)s:%(caller_line)s] - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    llm_handler.setFormatter(llm_formatter)
    llm_logger.addHandler(llm_handler)
    
    return llm_log_file


def get_caller_info():
    """Get information about the calling function.
    
    Returns:
        Dict with caller file, function, and line number
    """
    frame = inspect.currentframe()
    try:
        # Go up the stack to find the actual caller (skip logging internals)
        caller_frame = frame.f_back.f_back.f_back
        if caller_frame:
            return {
                'caller_file': Path(caller_frame.f_code.co_filename).name,
                'caller_function': caller_frame.f_code.co_name,
                'caller_line': caller_frame.f_lineno
            }
    finally:
        del frame
    
    return {
        'caller_file': 'unknown',
        'caller_function': 'unknown',
        'caller_line': 0
    }
