"""The JSON endpoints of the dashboard for the log and the log level."""

from __future__ import annotations

import logging

from aiohttp import web

from core.config import LOG_LEVELS, Settings
from core.log import LOG_BUFFER, get_log_level, set_log_level
from core.web.changes import changes_allowed, json_error, read_change

logger = logging.getLogger(__name__)

MAX_LOG_ENTRIES = 500  # per request


class LogApi:
    """``/api/logs`` and ``/api/log-level``."""

    def __init__(self, settings: Settings):
        """Create the endpoints. The log level can only be changed with ``WEB_PASSWORD``."""
        self.settings = settings

    def add_routes(self, router: web.UrlDispatcher) -> None:
        """Register the endpoints."""
        router.add_get('/api/logs', self.get_logs)
        router.add_put('/api/log-level', self.set_log_level)

    async def get_logs(self, request: web.Request) -> web.StreamResponse:
        """Return the log entries after the ID in ``?after=`` and the current log level."""
        try:
            after = max(int(request.query.get('after', 0)), 0)
        except ValueError:
            return json_error('after must be a number.', 400)
        return web.json_response({
            'entries': LOG_BUFFER.entries(after, MAX_LOG_ENTRIES),
            # Lower than the client's last ID after a restart of the bot, so it starts over.
            'last_id': LOG_BUFFER.last_id,
            'level': get_log_level(),
            'levels': list(LOG_LEVELS),
            'editable': changes_allowed(self.settings),
        })

    async def set_log_level(self, request: web.Request) -> web.StreamResponse:
        """Change the log level until the next restart (``{"level": "DEBUG"}``)."""
        body = await read_change(request, self.settings, 'the log level')
        if isinstance(body, web.Response):
            return body
        level = str(body.get('level', '')).upper()
        if level not in LOG_LEVELS:
            return json_error(f"Log level must be one of {', '.join(LOG_LEVELS)}.", 400)
        previous = get_log_level()
        set_log_level(level)
        # WARNING, so the change is visible whatever the new level is.
        logger.warning('Log level changed from %s to %s in the dashboard (%s), until the next restart',
                       previous, level, request.remote)
        return web.json_response({'level': get_log_level()})
