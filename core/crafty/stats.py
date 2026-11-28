"""Helpers to read the server IDs and stats that Crafty returns."""

from __future__ import annotations

import ast
import uuid
from typing import Any, List, Optional

from core.crafty.http import JsonDict

# Crafty sends the version as "False" while it is unknown.
_UNKNOWN_VERSIONS = {'', 'None', 'False'}
_BUSY_STATES = (('waiting_start', 'starting'), ('updating', 'updating'), ('importing', 'importing'))


def parse_server_id(value: str) -> Optional[str]:
    """Return the canonical form of a server ID (a UUID), or ``None`` if it is invalid."""
    try:
        return str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError):
        return None


def _is_true(value: Any) -> bool:
    """Crafty returns some flags as booleans and others as the strings 'True'/'False'."""
    return str(value).lower() == 'true'


def player_count(stats: JsonDict) -> Optional[int]:
    """Return the number of players online, or ``None`` if it is unknown."""
    # Crafty gets the player count by pinging the server. If the ping fails (the server is still
    # starting, doesn't answer pings, or the port is configured wrong), ``online`` is reported as 0,
    # so 0 only counts if ``int_ping_results`` says the ping worked.
    online = stats.get('online')
    if isinstance(online, int) and online > 0:
        return int(online)
    return 0 if _is_true(stats.get('int_ping_results')) else None


def _parse_list(text: str) -> Any:
    try:
        return ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return None


def player_names(stats: JsonDict) -> List[str]:
    """Return the names of the online players (Crafty sends them as a stringified list)."""
    players = stats.get('players')
    if isinstance(players, str):
        players = _parse_list(players)
    return [str(player) for player in players] if isinstance(players, (list, tuple)) else []


def busy_state(stats: JsonDict) -> Optional[str]:
    """Return what the server is busy with (starting, updating, importing), or ``None``."""
    return next((state for field, state in _BUSY_STATES if _is_true(stats.get(field))), None)


def server_version(stats: JsonDict) -> Optional[str]:
    """Return the game version of a running server, or ``None`` if it is unknown."""
    version = str(stats.get('version'))
    return version if stats.get('running') and version not in _UNKNOWN_VERSIONS else None
