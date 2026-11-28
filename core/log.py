"""Logging setup of the bot."""

# All output goes through the root logger. LOG_LEVEL controls the loggers of the bot itself
# (core.*). Third-party libraries (discord.py, requests, urllib3...) never log below INFO, because
# their DEBUG output is extremely verbose and can contain message contents and request payloads.

from __future__ import annotations

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import List, Optional, Union

from core.log_buffer import LOG_BUFFER, LogBuffer

__all__ = ['LOG_BUFFER', 'LogBuffer', 'get_log_level', 'set_log_level', 'setup_logging']

LOG_FORMAT = '%(asctime)s - [%(name)s] - [%(levelname)s] -> %(message)s'
LOG_FILE_MAX_BYTES = 5 * 1024 * 1024
LOG_FILE_BACKUP_COUNT = 3

APP_LOGGER = 'core'


def set_log_level(level: Union[int, str]) -> None:
    """Change the level of the bot loggers at runtime. Libraries never go below INFO."""
    if isinstance(level, str):
        level = logging.getLevelName(level.upper())
    if not isinstance(level, int):
        raise ValueError(f'Invalid log level {level!r}')
    logging.getLogger().setLevel(max(level, logging.INFO))
    logging.getLogger(APP_LOGGER).setLevel(level)


def get_log_level() -> str:
    """Return the name of the current level of the bot loggers."""
    return logging.getLevelName(logging.getLogger(APP_LOGGER).getEffectiveLevel())


def setup_logging(level: Union[int, str] = logging.INFO, log_file: Optional[str] = None) -> None:
    """Configure the root logger for the bot loggers' ``level``. Can be called again to change it."""
    # Besides stderr and the optional log_file (rotated at 5 MB, three old files are kept), every
    # record goes to LOG_BUFFER, which the web dashboard shows.
    formatter = logging.Formatter(LOG_FORMAT)
    handlers: List[logging.Handler] = [logging.StreamHandler(sys.stderr)]
    if log_file:
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.handlers.RotatingFileHandler(
            log_file, maxBytes=LOG_FILE_MAX_BYTES, backupCount=LOG_FILE_BACKUP_COUNT, encoding='utf-8'))

    root = logging.getLogger()
    for handler in root.handlers[:]:
        root.removeHandler(handler)
        if handler is not LOG_BUFFER:  # keep the buffer and its entries across reconfigurations
            handler.close()
    for handler in handlers:
        handler.setFormatter(formatter)
        root.addHandler(handler)
    root.addHandler(LOG_BUFFER)

    set_log_level(level)
