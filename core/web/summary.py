"""Reduces a Crafty server and its stats to what the dashboard shows."""

from __future__ import annotations

from typing import Any, Dict, Optional

from core.crafty import JsonDict, busy_state, player_count, player_names, server_version
from core.formatting import format_memory

# Values that only exist while a server is running.
_STOPPED = {'players': None, 'player_names': [], 'cpu': None, 'memory': None, 'memory_percent': None}


def _address(server: JsonDict) -> Optional[str]:
    ip = server.get('server_ip')
    return f"{ip}:{server.get('server_port', '?')}" if ip else None


def _state(stats: JsonDict) -> Optional[str]:
    return busy_state(stats) or ('crashed' if stats.get('crashed') else None)


def _runtime(stats: JsonDict) -> Dict[str, Any]:
    return {
        'players': player_count(stats),
        'player_names': player_names(stats),
        'cpu': stats.get('cpu'),
        'memory': format_memory(stats.get('mem')),
        'memory_percent': stats.get('mem_percent'),
    }


def summarize_server(server: JsonDict, stats: Optional[JsonDict], error: Optional[str] = None) -> Dict[str, Any]:
    """Return the dashboard view of a server. Without ``stats`` (they failed to load) ``error`` says why."""
    stats = stats or {}
    running = bool(stats.get('running'))
    return {
        'id': server.get('server_id'),
        'name': server.get('server_name') or server.get('server_id'),
        'type': server.get('type'),
        'address': _address(server),
        'running': running,
        'state': _state(stats),
        'max_players': stats.get('max') or None,
        'version': server_version(stats),
        **(_runtime(stats) if running else {**_STOPPED, 'player_names': []}),
        'error': error,
    }
