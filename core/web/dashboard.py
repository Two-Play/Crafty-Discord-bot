"""The web dashboard: a status page with feature flags and logs. Only loaded when ``WEB_ENABLED=true``."""

from __future__ import annotations

import errno
import logging
import socket
from typing import TYPE_CHECKING, Optional

from aiohttp import web
from discord.ext import commands

from core.web.api import StatusApi
from core.web.changes import changes_allowed
from core.web.logs_api import LogApi
from core.web.security import security_middleware
from core.web.static import StaticFiles
from core.web.status import StatusCollector

if TYPE_CHECKING:
    from core.bot import CraftyBot

logger = logging.getLogger(__name__)

_BIND_ERRORS = {
    errno.EADDRINUSE: 'port {port} is already in use, set WEB_PORT to a free port or stop the other program',
    errno.EACCES: 'no permission to use port {port}, use a port above 1023',
    errno.EADDRNOTAVAIL: 'WEB_HOST {host!r} is not an address of this machine, use 127.0.0.1 or 0.0.0.0',
}


class DashboardStartError(Exception):
    """Raised when the web server of the dashboard can't be started."""


def _is_unknown_address(exc: OSError) -> bool:
    # asyncio drops the errno of EADDRNOTAVAIL and only says it could not bind on any address.
    return isinstance(exc, socket.gaierror) or str(exc).startswith('could not bind on any address')


def describe_bind_error(exc: OSError, host: str, port: int) -> str:
    """Turn the error of binding the web server into a message that says what to change."""
    known = exc.errno in _BIND_ERRORS or not _is_unknown_address(exc)
    template = _BIND_ERRORS.get(exc.errno if known else errno.EADDRNOTAVAIL)
    return template.format(host=host, port=port) if template else str(exc)


class WebDashboard(commands.Cog):
    """Runs the web server of the dashboard while the cog is loaded."""

    def __init__(self, bot: CraftyBot):
        """Create the web app. The server only starts in ``cog_load``."""
        self.bot = bot
        self.status = StatusCollector(bot)
        self._runner: Optional[web.AppRunner] = None
        self.app = web.Application(middlewares=[security_middleware(bot.settings)])
        for routes in (StatusApi(bot, self.status), LogApi(bot.settings), StaticFiles()):
            routes.add_routes(self.app.router)

    async def cog_load(self) -> None:
        """Start the web server, or raise DashboardStartError (with nothing left running) if it can't listen."""
        settings = self.bot.settings
        runner = web.AppRunner(self.app, access_log=None)
        await runner.setup()
        try:
            await web.TCPSite(runner, settings.web_host, settings.web_port).start()
        except OSError as exc:
            await runner.cleanup()
            raise DashboardStartError(
                f'Cannot start the web dashboard on {settings.web_host}:{settings.web_port}: '
                f'{describe_bind_error(exc, settings.web_host, settings.web_port)}') from exc
        self._runner = runner
        logger.info('Web dashboard running on http://%s:%d%s', settings.web_host, settings.web_port,
                    '' if changes_allowed(settings) else ' (no WEB_PASSWORD set, anyone who can reach it can see it)')

    async def cog_unload(self) -> None:
        """Stop the web server."""
        if self._runner is not None:
            await self._runner.cleanup()
            self._runner = None
            logger.info('Web dashboard stopped')
