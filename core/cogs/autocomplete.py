"""Autocomplete for the server and backup arguments of the slash commands."""

from __future__ import annotations

import logging
from typing import Iterable, List

from discord import Interaction, app_commands

from core.cache import TimedCache
from core.crafty import CraftyAPIError, CraftyClient, JsonDict, parse_server_id

logger = logging.getLogger(__name__)

SERVER_LIST_CACHE_TTL = 60  # seconds
BACKUP_LIST_CACHE_TTL = 30  # seconds
MAX_AUTOCOMPLETE_CHOICES = 25  # Discord limit
MAX_CHOICE_LENGTH = 100  # Discord limit for the name and the value of a choice


def make_choice(name: str, value: str) -> app_commands.Choice[str]:
    """Build an autocomplete choice that fits Discord's length limits."""
    return app_commands.Choice(name=name[:MAX_CHOICE_LENGTH], value=value[:MAX_CHOICE_LENGTH])


def matching_choices(entries: Iterable[JsonDict], current: str, id_key: str,
                     name_key: str) -> List[app_commands.Choice[str]]:
    """Return a choice for each entry whose name (or ID without a name) starts with the typed text."""
    current = current.lower()
    choices = []
    for entry in entries:
        name = str(entry.get(name_key) or entry[id_key])
        if name.lower().startswith(current):
            choices.append(make_choice(name, str(entry[id_key])))
    return choices[:MAX_AUTOCOMPLETE_CHOICES]


class Autocomplete:
    """Suggests servers and backups. The Crafty responses are cached, since Discord asks on every key press."""

    def __init__(self, client: CraftyClient):
        """Create the autocomplete with empty caches."""
        self._client = client
        self._servers = TimedCache(SERVER_LIST_CACHE_TTL)
        self._backups = TimedCache(BACKUP_LIST_CACHE_TTL)

    async def servers(self, current: str) -> List[app_commands.Choice[str]]:
        """Suggest servers whose name starts with the typed text."""
        try:
            servers = await self._servers.get(None, self._client.list_servers)
        except CraftyAPIError as exc:
            logger.warning('Autocomplete could not load the server list: %s', exc)
            return []
        return matching_choices(servers, current, 'server_id', 'server_name')

    async def backups(self, interaction: Interaction, current: str) -> List[app_commands.Choice[str]]:
        """Suggest the backups of the server selected in the same command, to the bot owner only."""
        # The backup command is owner-only, so the names of the backups are too.
        if not await interaction.client.is_owner(interaction.user):
            return []
        server_id = parse_server_id(getattr(interaction.namespace, 'server_id', None))
        if server_id is None:
            return []
        try:
            backups = await self._backups.get(server_id, lambda: self._client.list_backups(server_id))
        except CraftyAPIError as exc:
            logger.warning('Autocomplete could not load the backups of server %s: %s', server_id, exc)
            return []
        # The value is the backup ID, which select_backup accepts as well, so long or duplicate names still work.
        return matching_choices(backups, current, 'backup_id', 'backup_name')
