"""Functions to format Crafty API data as Discord message text."""

from typing import Any, Dict, Iterable, List

from core.crafty import busy_state, server_version
from core.values import format_memory, format_players

__all__ = ['format_memory', 'format_players', 'format_server_list', 'format_server_stats', 'split_message']

DISCORD_MESSAGE_LIMIT = 2000


def split_message(parts: Iterable[str], limit: int = DISCORD_MESSAGE_LIMIT) -> List[str]:
    """Join the parts into as few messages as possible that each fit Discord's length limit."""
    # A part is never split, so code blocks stay intact; parts longer than the limit are cut.
    messages: List[str] = []
    current = ''
    for part in parts:
        part = part[:limit]
        if current and len(current) + len(part) > limit:
            messages.append(current)
            current = ''
        current += part
    if current:
        messages.append(current)
    return messages


def format_server_list(servers: Iterable[Dict[str, Any]]) -> List[str]:
    """Format a list of servers (ID, name, IP and port) as one code block per server."""
    return [
        f"```\nID: {server.get('server_id', '-')}\n"
        f"Server: {server.get('server_name', '')}\n"
        f"  IP: {server.get('server_ip', 'unknown')}\n"
        f"  Port: {server.get('server_port', 'unknown')}\n```\n"
        for server in servers
    ]


def format_server_stats(stats: Dict[str, Any]) -> str:
    """Format the statistics of a server as a code block (players, version, CPU and RAM only while it runs)."""
    world = stats.get('world_name') or 'unknown'
    running = bool(stats.get('running', False))
    lines = [f'World: {world}', f'Running: {running}']
    state = busy_state(stats)
    if state:
        lines.append(f'Status: {state}')
    elif stats.get('crashed'):
        lines.append('Status: crashed')

    if running:
        lines += [
            f'Players: {format_players(stats)}',
            f"Version: {server_version(stats) or 'unknown'}",
            f"CPU: {stats.get('cpu', '?')}%",
            f"RAM: {format_memory(stats.get('mem'))} ({stats.get('mem_percent', '?')}%)",
        ]
    return '```\n' + '\n'.join(lines) + '\n```\n'
