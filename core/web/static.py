"""The files of the dashboard page, read once and then served from memory."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Optional

from aiohttp import web

from core.web.security import Handler

logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).resolve().parent / 'static'
# Listed explicitly, so only these files can ever be served.
STATIC_FILES = ('index.html', 'app.css', 'app.js', 'api.js', 'status.js', 'servers.js', 'flags.js', 'logs.js',
                'log-view.js')
CONTENT_TYPES = {'.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css'}


def url_path(file_name: str) -> str:
    """Return the URL of a static file: the page is served at ``/``, the other files under their name."""
    return '/' if file_name == 'index.html' else f'/{file_name}'


class StaticFiles:
    """Serves the files in ``STATIC_DIR``."""

    def __init__(self) -> None:
        """Create the file server. Files are read on the first request."""
        self._cache: Dict[str, bytes] = {}

    def add_routes(self, router: web.UrlDispatcher) -> None:
        """Add a GET route for every static file."""
        for file_name in STATIC_FILES:
            router.add_get(url_path(file_name), self.handler(file_name))

    def handler(self, file_name: str) -> Handler:
        """Return the request handler that serves one file."""
        content_type = CONTENT_TYPES[Path(file_name).suffix]

        async def handle(_request: web.Request) -> web.StreamResponse:
            body = self._read(file_name)
            if body is None:
                return web.Response(status=500, text='Dashboard files are missing, check the bot logs.')
            return web.Response(body=body, content_type=content_type, charset='utf-8')
        return handle

    def _read(self, file_name: str) -> Optional[bytes]:
        if file_name not in self._cache:
            try:
                self._cache[file_name] = (STATIC_DIR / file_name).read_bytes()
            except OSError as exc:
                logger.error('Dashboard file %s cannot be read: %s', file_name, exc)
                return None
        return self._cache[file_name]
