"""Formats single values of the Crafty stats for humans."""

from typing import Any, Dict

from core.crafty import player_count, player_names

MAX_LISTED_PLAYERS = 20


def format_memory(value: Any) -> str:
    """Format the memory usage, which Crafty reports in bytes, e.g. ``1.5 GB``."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return str(value) if value not in (None, '') else '?'
    size = float(value)
    for unit in ('B', 'KB', 'MB', 'GB'):
        if abs(size) < 1024:
            return f'{size:.0f} {unit}' if unit == 'B' else f'{size:.1f} {unit}'
        size /= 1024
    return f'{size:.1f} TB'


def format_players(stats: Dict[str, Any]) -> str:
    """Format the player count with the maximum and the player names, e.g. ``2/20 (Steve, Alex)``."""
    count = player_count(stats)
    if count is None:
        return 'unknown (Crafty cannot ping the server)'

    max_players = stats.get('max')
    text = f'{count}/{max_players}' if max_players else str(count)
    names = player_names(stats)
    if len(names) > MAX_LISTED_PLAYERS:
        names = names[:MAX_LISTED_PLAYERS] + [f'and {len(names) - MAX_LISTED_PLAYERS} more']
    if names:
        text += f" ({', '.join(names)})"
    return text
