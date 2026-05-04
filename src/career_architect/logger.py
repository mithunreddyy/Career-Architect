from __future__ import annotations

import logging
import sys

from career_architect.config import config


def setup_logger(name: str = "career_architect") -> logging.Logger:
    """Configure and return the standard application logger."""
    logger = logging.getLogger(name)
    
    # Only configure if no handlers exist to prevent duplicate logs
    if not logger.handlers:
        logger.setLevel(config.log_level)
        handler = logging.StreamHandler(sys.stdout)
        
        # Determine format based on log level
        if config.log_level <= logging.DEBUG:
            fmt = "[%(asctime)s] %(levelname)s [%(name)s.%(funcName)s:%(lineno)d] %(message)s"
        else:
            fmt = "[%(asctime)s] %(levelname)s - %(message)s"
            
        formatter = logging.Formatter(fmt, datefmt="%Y-%m-%d %H:%M:%S")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
    return logger


logger = setup_logger()
