"""The owner-only command that starts a Crafty backup."""

from __future__ import annotations

import logging
from typing import List, Optional

from discord import Interaction, app_commands
from discord.ext import commands

from core.cogs.base import CraftyCog, ServerId
from core.crafty import JsonDict

logger = logging.getLogger(__name__)


def backup_label(backup: JsonDict) -> str:
    """Return the name of a backup configuration, or its ID if it has no name."""
    return str(backup.get('backup_name') or backup['backup_id'])


def _matches(backup: JsonDict, wanted: str) -> bool:
    return wanted in (str(backup.get('backup_name', '')).lower(), str(backup.get('backup_id', '')).lower())


def select_backup(backups: List[JsonDict], name: Optional[str]) -> Optional[JsonDict]:
    """Pick the backup by name or ID, or without a name the default one (or the only one)."""
    if name:
        wanted = name.strip().lower()
        return next((backup for backup in backups if _matches(backup, wanted)), None)
    default = next((backup for backup in backups if backup.get('default')), None)
    return default or (backups[0] if len(backups) == 1 else None)


def missing_backup_message(backups: List[JsonDict], name: Optional[str]) -> str:
    """Explain that the requested backup (or a default one) doesn't exist and list the available ones."""
    names = ', '.join(f'`{backup_label(backup)}`' for backup in backups)
    prefix = f'Backup `{name}` not found' if name else 'No default backup configured'
    return f'{prefix}. Available backups: {names}'


class BackupCommands(CraftyCog, name='Backups'):
    """Command to back up the Crafty servers."""

    async def backup_autocomplete(self, interaction: Interaction, current: str) -> List[app_commands.Choice[str]]:
        """Suggest the backup configurations of the server selected in the same command (owner only)."""
        return await self._autocomplete.backups(interaction, current)

    @commands.hybrid_command(name='backup', description='create a backup of a server (owner only)')
    @commands.is_owner()
    @app_commands.autocomplete(server_id=CraftyCog.server_autocomplete, backup=backup_autocomplete)
    async def backup(self, ctx: commands.Context, server_id: ServerId, *, backup: Optional[str] = None) -> None:
        """Start a backup of a server. Without a backup name the default backup configuration is used."""
        backups = await self._client.list_backups(server_id)
        if not backups:
            await ctx.reply('No backup configured for this server. Create one in Crafty first.')
            return
        selected = select_backup(backups, backup)
        if selected is None:
            await ctx.reply(missing_backup_message(backups, backup))
            return

        name = backup_label(selected)
        await self._client.run_backup(server_id, selected['backup_id'])
        logger.info('Backup %s (%s) of server %s started by %s (%s)', name, selected['backup_id'], server_id,
                    ctx.author, ctx.author.id)
        await ctx.reply(f'Backup `{name}` started. Crafty runs it in the background.')
