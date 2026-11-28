"""Collects the status of the bot and of every Crafty server for the dashboard."""

from __future__ import annotations

import asyncio
import logging
import math
import time
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Dict, List

from core import __version__
from core.cache import TimedCache
from core.crafty import CraftyAPIError, JsonDict
from core.web.summary import summarize_server

if TYPE_CHECKING:
    from core.bot import CraftyBot

logger = logging.getLogger(__name__)

SNAPSHOT_CACHE_TTL = 15  # seconds, so page refreshes don't hammer Crafty
CRAFTY_UNREACHABLE = 'Crafty Controller is not reachable. Check the bot logs for details.'


def _summary(server: JsonDict, stats: Any) -> Dict[str, Any]:
    """Summarize a server, or log why its stats (an exception then) could not be loaded."""
    if not isinstance(stats, BaseException):
        return summarize_server(server, stats)
    if isinstance(stats, CraftyAPIError):
        logger.warning('Dashboard could not load the stats of %s: %s', server['server_id'], stats)
    else:
        logger.error('Unexpected error while loading the stats of %s', server['server_id'], exc_info=stats)
    return summarize_server(server, None, 'Stats not available')


class StatusCollector:
    """Builds the status snapshot and caches it for a few seconds."""

    def __init__(self, bot: CraftyBot):
        """Create the collector for the given bot."""
        self.bot = bot
        self._started = time.monotonic()
        self._cache = TimedCache(SNAPSHOT_CACHE_TTL)

    def invalidate(self) -> None:
        """Rebuild the snapshot on the next request, e.g. after a feature flag changed."""
        self._cache.clear()

    async def snapshot(self) -> Dict[str, Any]:
        """Return the current status, cached for a few seconds."""
        return await self._cache.get(None, self._collect)

    async def _collect(self) -> Dict[str, Any]:
        try:
            servers, error = await self._servers(), None
        except CraftyAPIError as exc:
            logger.warning('Dashboard could not load the server list: %s', exc)
            servers, error = [], CRAFTY_UNREACHABLE
        return {
            'bot': self._bot_status(),
            'servers': servers,
            'error': error,
            'updated': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        }

    async def _servers(self) -> List[Dict[str, Any]]:
        crafty = self.bot.crafty
        server_list = await crafty.list_servers()
        results = await asyncio.gather(*(crafty.get_stats(server['server_id']) for server in server_list),
                                       return_exceptions=True)
        return [_summary(server, result) for server, result in zip(server_list, results)]

    def _bot_status(self) -> Dict[str, Any]:
        bot = self.bot
        latency = bot.latency
        return {
            'connected': bot.is_ready() and not bot.is_closed(),
            'user': str(bot.user) if bot.user else None,
            'version': __version__,
            'latency_ms': round(latency * 1000) if math.isfinite(latency) else None,
            'guilds': len(bot.guilds),
            'uptime_seconds': round(time.monotonic() - self._started),
            'auto_stop': bot.settings.auto_stop_interval if bot.flags.is_enabled('auto_stop') else None,
        }
