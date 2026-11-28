import unittest
from unittest.mock import AsyncMock, MagicMock

from core.cogs.backups import BackupCommands, missing_backup_message, select_backup
from core.crafty import CraftyAPIError

SERVER_ID = 'ff231030-910c-4aaa-bd83-50e03aedab1c'


class TestBackupCommands(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.client = MagicMock()
        self.cog = BackupCommands(self.client)
        self.ctx = MagicMock()
        self.ctx.reply = AsyncMock()

    async def invoke(self, command, *args, **kwargs):
        await command.callback(self.cog, self.ctx, *args, **kwargs)

    def reply_text(self):
        return self.ctx.reply.call_args.args[0]

    def set_backups(self, *backups):
        self.client.list_backups = AsyncMock(return_value=list(backups))
        self.client.run_backup = AsyncMock()

    async def test_backup_default(self):
        self.set_backups({'backup_id': 'b1', 'backup_name': 'Weekly'},
                         {'backup_id': 'b2', 'backup_name': 'Default', 'default': True})
        with self.assertLogs('core.cogs.backups', level='INFO'):
            await self.invoke(self.cog.backup, SERVER_ID)
        self.client.run_backup.assert_awaited_once_with(SERVER_ID, 'b2')
        self.assertIn('`Default` started', self.reply_text())

    async def test_backup_by_name(self):
        self.set_backups({'backup_id': 'b1', 'backup_name': 'Weekly'},
                         {'backup_id': 'b2', 'backup_name': 'Default', 'default': True})
        with self.assertLogs('core.cogs.backups', level='INFO'):
            await self.invoke(self.cog.backup, SERVER_ID, backup='weekly')
        self.client.run_backup.assert_awaited_once_with(SERVER_ID, 'b1')

    async def test_backup_unknown_name(self):
        self.set_backups({'backup_id': 'b1', 'backup_name': 'Weekly'})
        await self.invoke(self.cog.backup, SERVER_ID, backup='daily')
        self.client.run_backup.assert_not_awaited()
        self.assertIn('`Weekly`', self.reply_text())

    async def test_backup_none_configured(self):
        self.set_backups()
        await self.invoke(self.cog.backup, SERVER_ID)
        self.client.run_backup.assert_not_awaited()
        self.assertIn('No backup configured', self.reply_text())

    async def test_backup_is_owner_only(self):
        self.assertTrue(self.cog.backup.checks)

    @staticmethod
    def interaction(server_id, owner=True):
        interaction = MagicMock()
        interaction.namespace.server_id = server_id
        interaction.client.is_owner = AsyncMock(return_value=owner)
        return interaction

    async def test_backup_autocomplete_hidden_from_non_owners(self):
        self.set_backups({'backup_id': 'b1', 'backup_name': 'Weekly'})
        self.assertEqual(await self.cog.backup_autocomplete(self.interaction(SERVER_ID, owner=False), ''), [])
        self.client.list_backups.assert_not_awaited()

    async def test_backup_autocomplete_uses_cache(self):
        self.set_backups({'backup_id': 'b1', 'backup_name': 'Weekly'})
        await self.cog.backup_autocomplete(self.interaction(SERVER_ID), 'w')
        await self.cog.backup_autocomplete(self.interaction(SERVER_ID), 'we')
        self.client.list_backups.assert_awaited_once()

    async def test_backup_autocomplete(self):
        self.set_backups({'backup_id': 'b1', 'backup_name': 'Weekly'}, {'backup_id': 'b2', 'backup_name': 'Daily'})
        choices = await self.cog.backup_autocomplete(self.interaction(SERVER_ID), 'we')
        self.assertEqual([(c.name, c.value) for c in choices], [('Weekly', 'b1')])

    async def test_backup_autocomplete_without_server(self):
        self.set_backups({'backup_id': 'b1'})
        self.assertEqual(await self.cog.backup_autocomplete(self.interaction(None), ''), [])
        self.client.list_backups.assert_not_awaited()

    async def test_backup_autocomplete_api_error(self):
        self.client.list_backups = AsyncMock(side_effect=CraftyAPIError('down'))
        with self.assertLogs('core.cogs.autocomplete', level='WARNING'):
            self.assertEqual(await self.cog.backup_autocomplete(self.interaction(SERVER_ID), ''), [])


class TestSelectBackup(unittest.TestCase):

    def test_single_backup_is_used_without_default(self):
        self.assertEqual(select_backup([{'backup_id': 'b1'}], None), {'backup_id': 'b1'})

    def test_no_default_among_several(self):
        self.assertIsNone(select_backup([{'backup_id': 'b1'}, {'backup_id': 'b2'}], None))

    def test_by_id(self):
        self.assertEqual(select_backup([{'backup_id': 'b1'}, {'backup_id': 'b2'}], 'B2'), {'backup_id': 'b2'})

    def test_default_wins_over_the_first(self):
        backups = [{'backup_id': 'b1'}, {'backup_id': 'b2', 'default': True}]
        self.assertEqual(select_backup(backups, None), {'backup_id': 'b2', 'default': True})

    def test_unknown_name(self):
        self.assertIsNone(select_backup([{'backup_id': 'b1', 'backup_name': 'Weekly'}], 'daily'))


class TestMissingBackupMessage(unittest.TestCase):

    def test_lists_the_available_backups(self):
        message = missing_backup_message([{'backup_id': 'b1', 'backup_name': 'Weekly'}, {'backup_id': 'b2'}], 'x')
        self.assertEqual(message, 'Backup `x` not found. Available backups: `Weekly`, `b2`')

    def test_without_name(self):
        self.assertTrue(missing_backup_message([{'backup_id': 'b1'}], None).startswith('No default backup'))


if __name__ == '__main__':
    unittest.main()
