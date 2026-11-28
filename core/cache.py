"""A small cache for values that are expensive to load, such as Crafty responses."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable, Hashable
from typing import Any, Dict, Tuple

Loader = Callable[[], Awaitable[Any]]


class TimedCache:
    """Keeps each loaded value for ``ttl`` seconds. Concurrent loads wait for each other."""

    def __init__(self, ttl: float):
        """Create an empty cache whose values expire after ``ttl`` seconds."""
        self._ttl = ttl
        self._entries: Dict[Hashable, Tuple[float, Any]] = {}
        self._lock = asyncio.Lock()

    async def get(self, key: Hashable, load: Loader) -> Any:
        """Return the cached value for ``key``, or load it with ``load`` if it is missing or expired."""
        async with self._lock:
            now = time.monotonic()
            entry = self._entries.get(key)
            if entry is None or now - entry[0] >= self._ttl:
                entry = (now, await load())
                self._entries[key] = entry
            return entry[1]

    def clear(self) -> None:
        """Forget all values, so the next ``get`` loads them again."""
        self._entries.clear()
