"""HTTP layer of the Crafty client: sends the requests and checks the responses."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, Optional

import requests
import urllib3

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 6  # seconds
MAX_LOGGED_BODY_LENGTH = 300

JsonDict = Dict[str, Any]


class CraftyAPIError(Exception):
    """Raised when a request to the Crafty API fails."""


def shorten(value: Any) -> str:
    """Return the repr of a value, cut to a length that fits into a log message."""
    text = repr(value)
    return text if len(text) <= MAX_LOGGED_BODY_LENGTH else text[:MAX_LOGGED_BODY_LENGTH] + '...'


def _is_error(body: Any, envelope: bool) -> bool:
    """With ``envelope`` the body must be ``{"status": "ok", ...}``, otherwise only ``"status": "error"`` fails."""
    status = body.get('status') if isinstance(body, dict) else None
    return status != 'ok' if envelope else status == 'error'


def _decode(response: requests.Response, request: str, envelope: bool) -> Any:
    """Return the JSON body of a response, or raise CraftyAPIError if the request failed."""
    if not response.ok:
        raise CraftyAPIError(f'{request} returned HTTP {response.status_code}')
    try:
        body = response.json()
    except ValueError as exc:
        raise CraftyAPIError(f'{request} returned invalid JSON') from exc
    if _is_error(body, envelope):
        raise CraftyAPIError(f'{request} returned an error: {shorten(body)}')
    return body


class CraftyHttp:
    """Sends requests to the Crafty API. The blocking requests run in a worker thread."""

    def __init__(self, base_url: str, token: Optional[str] = None, *, verify_ssl: bool = False,
                 timeout: float = DEFAULT_TIMEOUT, session: Optional[requests.Session] = None):
        """Create the client. Without ``token``, call ``login`` before the first request."""
        self._base_url = base_url.rstrip('/')
        self._verify_ssl = verify_ssl
        self._timeout = timeout
        self._session = session or requests.Session()
        if token:
            self.set_token(token)
        if not verify_ssl:
            # Crafty usually runs with a self-signed certificate.
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    def set_token(self, token: str) -> None:
        """Use the given API token for all following requests."""
        self._session.headers['Authorization'] = f'Bearer {token}'

    def close(self) -> None:
        """Close the underlying HTTP session."""
        self._session.close()

    def _request(self, method: str, path: str, payload: Optional[JsonDict] = None, *,
                 envelope: bool = True) -> Any:
        """Send a request and return the decoded body (see ``_is_error`` for ``envelope``)."""
        start = time.monotonic()
        try:
            response = self._session.request(method, self._base_url + path, json=payload,
                                             timeout=self._timeout, verify=self._verify_ssl)
        except requests.RequestException as exc:
            raise CraftyAPIError(f'{method} {path} failed: {exc}') from exc
        logger.debug('%s %s -> HTTP %d (%.0f ms)', method, path, response.status_code,
                     (time.monotonic() - start) * 1000)
        return _decode(response, f'{method} {path}', envelope)

    async def _call(self, method: str, path: str, payload: Optional[JsonDict] = None, *,
                    envelope: bool = True) -> Any:
        return await asyncio.to_thread(self._request, method, path, payload, envelope=envelope)

    async def _get_data(self, path: str) -> Any:
        """GET an endpoint and return its ``data`` field."""
        body = await self._call('GET', path)
        if 'data' not in body:
            raise CraftyAPIError(f'GET {path} returned no data: {shorten(body)}')
        return body['data']
