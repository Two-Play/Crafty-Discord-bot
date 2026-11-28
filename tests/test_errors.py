import logging
import unittest
from unittest.mock import MagicMock

from discord.ext import commands

from core.crafty import CraftyAPIError
from core.errors import UNEXPECTED_ERROR, error_details, find_rule
from core.flags import FeatureDisabled


class TestFindRule(unittest.TestCase):

    def test_subclasses_get_their_own_rule(self):
        # FeatureDisabled is a CheckFailure, MissingRequiredArgument a UserInputError.
        self.assertIs(find_rule(FeatureDisabled('stop')).error, FeatureDisabled)
        self.assertIs(find_rule(commands.CheckFailure()).error, commands.CheckFailure)
        missing = commands.MissingRequiredArgument(MagicMock())
        self.assertIn('Missing required argument', find_rule(missing).reply_for(missing))

    def test_user_input_error_replies_with_its_message(self):
        error = commands.BadArgument('Invalid server ID.')
        self.assertEqual(find_rule(error).reply_for(error), 'Invalid server ID.')

    def test_crafty_errors_hide_the_details(self):
        error = CraftyAPIError('GET /api/v2/servers returned HTTP 500')
        rule = find_rule(error)
        self.assertEqual(rule.level, logging.WARNING)
        self.assertNotIn('500', rule.reply_for(error))

    def test_unknown_errors_are_logged_with_traceback(self):
        rule = find_rule(ValueError('boom'))
        self.assertIs(rule, UNEXPECTED_ERROR)
        self.assertTrue(rule.trace)


class TestErrorDetails(unittest.TestCase):

    def test_without_command(self):
        ctx = MagicMock(command=None, invoked_with='nope', guild=None, interaction=None)
        ctx.author.__str__.return_value = 'alice'
        ctx.author.id = 7
        details = error_details(ctx, commands.CheckFailure())
        self.assertEqual(details['command'], 'nope')
        self.assertEqual(details['origin'], 'alice (7) in DM [prefix]')
        self.assertEqual(details['error'], 'CheckFailure')  # errors without a message are named


if __name__ == '__main__':
    unittest.main()
