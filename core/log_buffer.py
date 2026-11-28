"""An in-memory log handler that keeps the last records for the web dashboard."""

from __future__ import annotations

import itertools
import logging
from collections import deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List

LOG_BUFFER_SIZE = 1000


class LogBuffer(logging.Handler):
    """Keeps the most recent log records in memory, for the web dashboard."""

    def __init__(self, capacity: int = LOG_BUFFER_SIZE):
        """Create an empty buffer for the last ``capacity`` records."""
        super().__init__()
        self._entries: Deque[Dict[str, Any]] = deque(maxlen=capacity)
        self._ids = itertools.count(1)
        self._formatter = logging.Formatter()

    def emit(self, record: logging.LogRecord) -> None:
        """Store the record as a JSON-ready entry with a new ID."""
        try:
            message = record.getMessage()
            if record.exc_info:
                message += '\n' + self._formatter.formatException(record.exc_info)
            elif record.exc_text:
                message += '\n' + record.exc_text
            entry = {
                'id': next(self._ids),
                'time': datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec='milliseconds'),
                'level': record.levelname,
                'logger': record.name,
                'message': message,
            }
        except Exception:  # pylint: disable=broad-exception-caught
            self.handleError(record)
            return
        self._entries.append(entry)

    @property
    def last_id(self) -> int:
        """ID of the newest entry, 0 if there is none. Starts again at 1 when the bot restarts."""
        with self.lock:
            return self._entries[-1]['id'] if self._entries else 0

    def entries(self, after: int = 0, limit: int = LOG_BUFFER_SIZE) -> List[Dict[str, Any]]:
        """Return the entries with an ID greater than ``after``, at most the last ``limit`` ones."""
        with self.lock:  # emit() runs under this lock too, which keeps the deque consistent
            entries = [entry for entry in self._entries if entry['id'] > after]
        return entries[-limit:] if limit > 0 else []


LOG_BUFFER = LogBuffer()
