"""Checks for the dashboard requests that change something (feature flags, log level)."""

from __future__ import annotations

import logging
from typing import Any, Dict, Union

from aiohttp import web

from core.config import Settings
from core.web.security import CSRF_HEADER

logger = logging.getLogger(__name__)


def json_error(message: str, status: int) -> web.Response:
    """Return a JSON error response, which app.js shows to the user."""
    return web.json_response({'error': message}, status=status)


def changes_allowed(settings: Settings) -> bool:
    """Return whether settings may be changed, which needs the password protection of WEB_PASSWORD."""
    return bool(settings.web_password)


async def read_change(request: web.Request, settings: Settings, what: str) -> Union[Dict[str, Any], web.Response]:
    """Check a request that changes ``what`` and return its JSON object body, or the error response to send."""
    if not changes_allowed(settings):
        return json_error(f'Set WEB_PASSWORD to change {what}.', 403)
    if request.headers.get(CSRF_HEADER) != '1' or request.content_type != 'application/json':
        logger.warning('Rejected change of %s without CSRF header from %s', what, request.remote)
        return json_error('Invalid request.', 400)
    try:
        body = await request.json()
    except ValueError:
        return json_error('Invalid JSON.', 400)
    return body if isinstance(body, dict) else json_error('Expected a JSON object.', 400)
