"""What the cogs with Crafty commands share: the server ID argument, feature flags and autocomplete."""

from __future__ import annotations

from typing import List, Optional

from discord import Interaction, app_commands
from discord.ext import commands

from core.cogs.autocomplete import Autocomplete
from core.crafty import CraftyClient, parse_server_id
from core.flags import FeatureDisabled, FeatureFlags


class ServerId(commands.Converter):
    """Converts the argument to a canonical server ID or rejects it."""

    async def convert(self, ctx: commands.Context, argument: str) -> str:  # pylint: disable=unused-argument
        """Return the canonical server ID, or raise BadArgument."""
        server_id = parse_server_id(argument)
        if server_id is None:
            raise commands.BadArgument('Invalid server ID. Use `>list` to get the server IDs.')
        return server_id


class CraftyCog(commands.Cog):
    """Base class of the cogs whose commands call Crafty and can be switched off by a feature flag."""

    def __init__(self, client: CraftyClient, flags: Optional[FeatureFlags] = None,
                 autocomplete: Optional[Autocomplete] = None):
        """Create the cog. Cogs that get the same ``autocomplete`` share its caches."""
        self._client = client
        self._flags = flags
        self._autocomplete = autocomplete or Autocomplete(client)

    def cog_check(self, ctx: commands.Context) -> bool:
        """Reject commands whose feature flag is off, for the prefix and the slash version."""
        if self._flags is not None and not self._flags.is_enabled(f'command_{ctx.command.name}'):
            raise FeatureDisabled(ctx.command.name)
        return True

    async def cog_before_invoke(self, ctx: commands.Context) -> None:
        """Defer the interaction, since Crafty can take longer than the 3 seconds Discord grants."""
        await ctx.defer()

    async def server_autocomplete(self, _interaction: Interaction, current: str) -> List[app_commands.Choice[str]]:
        """Suggest servers whose name starts with the typed text."""
        return await self._autocomplete.servers(current)
