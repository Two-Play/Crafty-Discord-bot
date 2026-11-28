"""The Crafty API endpoints that the bot uses."""

from __future__ import annotations

import logging
from enum import Enum
from typing import Any, List, Optional

from core.crafty.http import CraftyAPIError, CraftyHttp, JsonDict, shorten

logger = logging.getLogger(__name__)

SERVERS_ENDPOINT = '/api/v2/servers'
LOGIN_ENDPOINT = '/api/v2/auth/login'


class ServerAction(str, Enum):
    """Power actions that can be executed on a server."""

    START = 'start_server'
    STOP = 'stop_server'
    RESTART = 'restart_server'
    BACKUP = 'backup_server'


def _backup_entries(body: Any) -> Any:
    """Unwrap the backup list: Crafty sends a dict keyed by backup ID, with or without the envelope."""
    if isinstance(body, dict) and body.get('status') == 'ok':
        body = body.get('data')
    return list(body.values()) if isinstance(body, dict) else body


def _entries_with(items: List[Any], key: str) -> List[JsonDict]:
    """Keep the objects that have a value for ``key`` (an ID), so callers can rely on it."""
    return [item for item in items if isinstance(item, dict) and item.get(key)]


class CraftyClient(CraftyHttp):
    """The Crafty API. The public methods are coroutines and raise CraftyAPIError on any failure."""

    async def login(self, username: str, password: str) -> None:
        """Log in with username and password and use the returned token from now on."""
        body = await self._call('POST', LOGIN_ENDPOINT, {'username': username, 'password': password})
        try:
            token = body['data']['token']
        except (KeyError, TypeError) as exc:
            raise CraftyAPIError('Login response did not contain a token') from exc
        self.set_token(token)
        logger.debug('Crafty accepted the login of %s', username)

    async def list_servers(self) -> List[JsonDict]:
        """Return all servers visible to the API user (servers without an ID are left out)."""
        servers = await self._get_data(SERVERS_ENDPOINT)
        if not isinstance(servers, list):
            raise CraftyAPIError(f'Unexpected server list: {shorten(servers)}')
        return _entries_with(servers, 'server_id')

    async def get_stats(self, server_id: str) -> JsonDict:
        """Return the current statistics (running state, players, CPU, RAM...) of a server."""
        stats = await self._get_data(f'{SERVERS_ENDPOINT}/{server_id}/stats')
        if not isinstance(stats, dict):
            raise CraftyAPIError(f'Unexpected stats: {shorten(stats)}')
        return stats

    async def run_action(self, server_id: str, action: ServerAction, action_id: Optional[str] = None) -> None:
        """Execute an action (start, stop, restart, backup) on a server."""
        path = f'{SERVERS_ENDPOINT}/{server_id}/action/{action.value}'
        if action_id:
            path += f'/{action_id}'
        await self._call('POST', path)

    async def list_backups(self, server_id: str) -> List[JsonDict]:
        """Return the backup configurations of a server (needs the BACKUP permission)."""
        body = await self._call('GET', f'{SERVERS_ENDPOINT}/{server_id}/backups', envelope=False)
        backups = _backup_entries(body)
        if not isinstance(backups, list):
            raise CraftyAPIError(f'Unexpected backup list: {shorten(backups)}')
        return _entries_with(backups, 'backup_id')

    async def run_backup(self, server_id: str, backup_id: str) -> None:
        """Start the backup with the given configuration. Crafty runs it in the background."""
        await self.run_action(server_id, ServerAction.BACKUP, backup_id)
