"""The JSON endpoints of the dashboard for the status and the feature flags."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from aiohttp import web

from core.flags import FlagError, FlagSaveError
from core.web.changes import changes_allowed, json_error, read_change
from core.web.status import StatusCollector

if TYPE_CHECKING:
    from core.bot import CraftyBot

logger = logging.getLogger(__name__)

_SWITCHED = {True: 'enabled', False: 'disabled'}  # flags.set only accepts booleans


class StatusApi:
    """``/healthz``, ``/api/status`` and ``/api/flags``."""

    def __init__(self, bot: CraftyBot, status: StatusCollector):
        """Create the endpoints for the given bot."""
        self.bot = bot
        self.status = status

    def add_routes(self, router: web.UrlDispatcher) -> None:
        """Register the endpoints."""
        router.add_get('/healthz', self.health)
        router.add_get('/api/status', self.get_status)
        router.add_get('/api/flags', self.get_flags)
        router.add_put('/api/flags/{name}', self.set_flag)

    @staticmethod
    async def health(_request: web.Request) -> web.StreamResponse:
        """Answer health checks (no password needed)."""
        return web.Response(text='ok')

    async def get_status(self, _request: web.Request) -> web.StreamResponse:
        """Return the status of the bot and of every server."""
        try:
            return web.json_response(await self.status.snapshot())
        except Exception:  # pylint: disable=broad-exception-caught
            logger.exception('Unexpected error while collecting the dashboard status')
            return json_error('Internal error, check the bot logs.', 500)

    def _flags_response(self) -> web.Response:
        return web.json_response({'flags': self.bot.flags.as_list(),
                                  'editable': changes_allowed(self.bot.settings)})

    async def get_flags(self, _request: web.Request) -> web.StreamResponse:
        """Return all feature flags with their values."""
        return self._flags_response()

    async def set_flag(self, request: web.Request) -> web.StreamResponse:
        """Switch a feature flag on or off (``{"enabled": true}``)."""
        body = await read_change(request, self.bot.settings, 'feature flags')
        if isinstance(body, web.Response):
            return body
        name, enabled = request.match_info['name'], body.get('enabled')
        try:
            self.bot.flags.set(name, enabled)
        except FlagSaveError as exc:
            logger.error('%s', exc)
            return json_error('The flag could not be saved, check the bot logs.', 500)
        except FlagError as exc:
            logger.warning('Feature flag change from %s failed: %s', request.remote, exc)
            return json_error(str(exc), 400)
        logger.info('Feature flag %s %s from the dashboard (%s)', name, _SWITCHED[enabled], request.remote)
        self.status.invalidate()  # the bot status shows the auto stop flag
        return self._flags_response()
