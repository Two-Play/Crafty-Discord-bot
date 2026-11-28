"""Commands to list, inspect, start, stop and restart Crafty servers."""

from __future__ import annotations

import logging

from discord import app_commands
from discord.ext import commands

from core.cogs.base import CraftyCog, ServerId
from core.crafty import ServerAction, busy_state, player_count
from core.formatting import format_server_list, format_server_stats, split_message

logger = logging.getLogger(__name__)

NO_SERVERS = 'No servers found. Make sure the Crafty user has a role with access to your servers.'


class ServerCommands(CraftyCog, name='Servers'):
    """Commands to control the Crafty servers."""

    async def _ensure_stoppable(self, ctx: commands.Context, server_id: str, verb: str) -> bool:
        """Reply and return False if the server is not running or players are online."""
        stats = await self._client.get_stats(server_id)
        players = player_count(stats)
        if not stats.get('running'):
            await ctx.reply('Server already stopped')
        elif players:
            await ctx.reply(f'cannot {verb} server: {players} Player(s) online')
        else:
            if players is None:
                # Without a working ping the player count is unknown. Don't block the command, since
                # some servers never answer pings, but leave a trace in case players were kicked.
                logger.warning('Player count of server %s is unknown, %s it anyway', server_id, verb)
            return True
        return False

    async def _run(self, ctx: commands.Context, server_id: str, action: ServerAction, done: str) -> None:
        """Execute the action, log who did it and confirm it with ``done`` (e.g. "stopped")."""
        await self._client.run_action(server_id, action)
        logger.info('Server %s %s by %s (%s)', server_id, done, ctx.author, ctx.author.id)
        await ctx.reply(f'Server {done}')

    @commands.hybrid_command(name='list', description='get server list')
    async def list_servers(self, ctx: commands.Context) -> None:
        """List all servers with their IDs."""
        servers = await self._client.list_servers()
        parts = ['Server information:\n', *format_server_list(servers)] if servers else [NO_SERVERS]
        first, *rest = split_message(parts)
        await ctx.reply(first)
        for message in rest:
            await ctx.send(message)

    @commands.hybrid_command(name='stats', description='get server stats')
    @app_commands.autocomplete(server_id=CraftyCog.server_autocomplete)
    async def stats(self, ctx: commands.Context, server_id: ServerId) -> None:
        """Show the statistics of a server."""
        stats = await self._client.get_stats(server_id)
        await ctx.reply(f'Server information:\n{format_server_stats(stats)}')

    @commands.hybrid_command(name='start', description='start a server')
    @app_commands.autocomplete(server_id=CraftyCog.server_autocomplete)
    async def start(self, ctx: commands.Context, server_id: ServerId) -> None:
        """Start a server."""
        stats = await self._client.get_stats(server_id)
        if stats.get('running'):
            await ctx.reply('Server already running')
            return
        state = busy_state(stats)
        if state:
            await ctx.reply(f'Server is already {state}')
            return
        await self._run(ctx, server_id, ServerAction.START, 'started')

    @commands.hybrid_command(name='stop', description='stop a server')
    @app_commands.autocomplete(server_id=CraftyCog.server_autocomplete)
    async def stop(self, ctx: commands.Context, server_id: ServerId) -> None:
        """Stop a server if no players are online."""
        if await self._ensure_stoppable(ctx, server_id, 'stop'):
            await self._run(ctx, server_id, ServerAction.STOP, 'stopped')

    @commands.hybrid_command(name='restart', description='restart a server')
    @app_commands.autocomplete(server_id=CraftyCog.server_autocomplete)
    async def restart(self, ctx: commands.Context, server_id: ServerId) -> None:
        """Restart a running server if no players are online."""
        if await self._ensure_stoppable(ctx, server_id, 'restart'):
            await self._run(ctx, server_id, ServerAction.RESTART, 'restarted')
