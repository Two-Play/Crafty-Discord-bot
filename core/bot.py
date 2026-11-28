"""The Discord bot: wires the Crafty client, the cogs and the error handling together."""

from __future__ import annotations

import logging
from typing import Optional

import discord
from discord.ext import commands

from core import __version__
from core.cogs.admin import AdminCommands
from core.cogs.auto_stop import AutoStop
from core.cogs.autocomplete import Autocomplete
from core.cogs.backups import BackupCommands
from core.cogs.servers import ServerCommands
from core.config import Settings
from core.crafty import CraftyClient
from core.errors import COMMAND_PREFIX, describe_context, error_details, find_rule, unwrap_error
from core.flags import FeatureFlags, flag_definitions
from core.help_command import HelpCommand
from core.web.dashboard import DashboardStartError, WebDashboard

logger = logging.getLogger(__name__)

__all__ = ['COMMAND_PREFIX', 'CraftyBot', 'describe_context', 'unwrap_error']


class CraftyBot(commands.Bot):
    """Discord bot that controls Crafty Controller servers."""

    def __init__(self, settings: Settings, crafty: CraftyClient):
        """Create the bot. Nothing connects before ``run``."""
        # The bot doesn't use voice, so the warnings about missing voice libraries are just noise.
        discord.VoiceClient.warn_nacl = False
        discord.VoiceClient.warn_dave = False
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix=COMMAND_PREFIX, intents=intents, help_command=HelpCommand())
        self.settings = settings
        self.crafty = crafty
        self.flags = FeatureFlags(flag_definitions(settings.auto_stop_enabled), settings.flags_file)

    @property
    def guild(self) -> Optional[discord.Object]:
        """The guild the slash commands are registered for, or None for global commands."""
        if self.settings.guild_id is None:
            return None
        return discord.Object(id=self.settings.guild_id)

    async def setup_hook(self) -> None:
        """Log in to Crafty if needed and load the cogs, before the bot connects to Discord."""
        if not self.settings.crafty_token:
            logger.info('No CRAFTY_TOKEN set, logging in with username and password')
            await self.crafty.login(self.settings.crafty_username, self.settings.crafty_password)
            logger.info('Logged in to Crafty as %s', self.settings.crafty_username)

        autocomplete = Autocomplete(self.crafty)  # shared, so both cogs use the same server list cache
        await self.add_cog(ServerCommands(self.crafty, self.flags, autocomplete))
        await self.add_cog(BackupCommands(self.crafty, self.flags, autocomplete))
        await self.add_cog(AdminCommands(self))
        # Always loaded, so the auto_stop feature flag can switch it on and off at runtime.
        await self.add_cog(AutoStop(self.crafty, self.settings.auto_stop_interval, self.flags))
        if self.settings.web_enabled:
            try:
                await self.add_cog(WebDashboard(self))
            except DashboardStartError as exc:
                # The dashboard is optional, so the bot keeps running without it.
                logger.error('%s. The bot keeps running without the dashboard.', exc)

        if self.guild is not None:
            self.tree.copy_global_to(guild=self.guild)
            logger.info('Slash commands registered for guild %s', self.settings.guild_id)
        else:
            logger.info('Slash commands registered globally')

    async def on_ready(self) -> None:
        """Log the connection."""
        # Also called after the bot reconnected to Discord.
        logger.info('Connected to Discord as %s (%s) in %d guild(s), Crafty Bot %s, Crafty at %s',
                    self.user, getattr(self.user, 'id', None), len(self.guilds), __version__,
                    self.settings.server_url)

    async def on_command(self, ctx: commands.Context) -> None:
        """Log every command invocation at DEBUG."""
        arguments = [arg for arg in ctx.args if not isinstance(arg, (commands.Cog, commands.Context))]
        logger.debug('%s invoked %s with %r %r', describe_context(ctx), ctx.command.qualified_name,
                     arguments, ctx.kwargs)

    async def on_command_completion(self, ctx: commands.Context) -> None:
        """Log that a command finished."""
        logger.debug('Command %s of %s completed', ctx.command.qualified_name, describe_context(ctx))

    async def on_command_error(self, context: commands.Context, exception: commands.CommandError,
                               /) -> None:
        """Log the error of a command and tell the user what went wrong (see ``core.errors``)."""
        error = unwrap_error(exception)
        rule = find_rule(error)
        rule.log(logger, error, error_details(context, error))
        await context.send(rule.reply_for(error))

    async def close(self) -> None:
        """Disconnect from Discord and close the Crafty session."""
        logger.info('Shutting down')
        await super().close()
        self.crafty.close()
