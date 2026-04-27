import logging
import logging.config
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

class JsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON for easy ingestion by log aggregators."""
    
    def format(self, record: logging.LogRecord) -> str:
        log_obj: Dict[str, Any] = {
            "timestamp": datetime.utcfromtimestamp(record.created).isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)
            
        # Add any extra fields passed via `extra={}`
        if hasattr(record, "extra_data"):
            log_obj.update(record.extra_data)
            
        return json.dumps(log_obj, ensure_ascii=False)

def setup_logging(
    log_file: str = "logs/app.log",
    console_level: int = logging.INFO,
    file_level: int = logging.DEBUG,
    max_bytes: int = 10 * 1024 * 1024,  # 10 MB
    backup_count: int = 5
) -> None:
    """
    Configure structured JSON logging to both console and rotating file.
    
    Args:
        log_file: Path to log file. Directories will be created if missing.
        console_level: Log level for console output.
        file_level: Log level for file output.
        max_bytes: Max size per log file before rotation.
        backup_count: Number of rotated files to keep.
    """
    # Ensure log directory exists
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    
    logging_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "json": {
                "()": JsonFormatter,
            },
            "simple": {
                "format": "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S"
            }
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "level": console_level,
                "formatter": "json",  # Use "simple" if you want human-readable console
                "stream": sys.stdout,
            },
            "file": {
                "class": "logging.handlers.RotatingFileHandler",
                "level": file_level,
                "formatter": "json",
                "filename": log_file,
                "maxBytes": max_bytes,
                "backupCount": backup_count,
                "encoding": "utf8",
            },
        },
        "root": {
            "level": "DEBUG",  # Capture everything, handlers filter
            "handlers": ["console", "file"]
        },
        "loggers": {
            # Quiet down noisy libraries if needed
            "urllib3": {"level": "WARNING"},
            "asyncio": {"level": "WARNING"},
        }
    }
    
    logging.config.dictConfig(logging_config)

def get_logger(name: str) -> logging.Logger:
    """Get a logger instance. Call setup_logging() once at app startup first."""
    return logging.getLogger(name)

# Optional: auto-setup when imported. Comment out if you want manual control.
# setup_logging()