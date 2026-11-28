"""How the errors of commands are logged and answered."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional, Type

from discord import app_commands
from discord.ext import commands

from core.crafty import CraftyAPIError
from core.flags import FeatureDisabled

COMMAND_PREFIX = '>'
_HELP_HINT = f'Use `{COMMAND_PREFIX}help` to get a list of available commands.'
_INVALID_INPUT = 'Invalid input for command %(command)s from %(origin)s: %(error)s'

_WRAPPER_ERRORS = (commands.CommandInvokeError, commands.HybridCommandError,
                   app_commands.CommandInvokeError)


@dataclass(frozen=True)
class ErrorRule:
    """How to handle one type of error: ``message`` is a %-style log template, without ``reply`` the error is sent."""

    error: Type[BaseException]
    level: int
    message: str
    reply: Optional[str] = None
    trace: bool = False

    def log(self, logger: logging.Logger, error: BaseException, details: Dict[str, Any]) -> None:
        """Log the error with the details of the command (see ``error_details``)."""
        logger.log(self.level, self.message, details, exc_info=error if self.trace else None)

    def reply_for(self, error: BaseException) -> str:
        """Return the message for the user."""
        return self.reply or str(error)


# The first rule whose type matches is used, so subclasses come before their base classes.
ERROR_RULES = (
    ErrorRule(commands.CommandNotFound, logging.DEBUG, '%(origin)s used unknown command %(invoked)r',
              f'Command not found. {_HELP_HINT}'),
    ErrorRule(commands.MissingRequiredArgument, logging.DEBUG, _INVALID_INPUT,
              f'Missing required argument. {_HELP_HINT}'),
    ErrorRule(commands.UserInputError, logging.DEBUG, _INVALID_INPUT),
    ErrorRule(FeatureDisabled, logging.DEBUG, '%(origin)s used disabled command %(command)s'),
    ErrorRule(commands.CheckFailure, logging.WARNING, '%(origin)s is not allowed to use command %(command)s: %(error)s',
              'You are not allowed to use this command.'),
    ErrorRule(CraftyAPIError, logging.WARNING, 'Command %(command)s of %(origin)s failed: %(error)s',
              'Request to Crafty Controller failed. Check the bot logs for details.'),
)
UNEXPECTED_ERROR = ErrorRule(BaseException, logging.ERROR, 'Unexpected error in command %(command)s of %(origin)s',
                             'An unexpected error occurred.', trace=True)


def unwrap_error(error: BaseException) -> BaseException:
    """Return the exception that was raised inside a command."""
    while isinstance(error, _WRAPPER_ERRORS):
        error = error.original
    return error


def describe_context(ctx: commands.Context) -> str:
    """Describe who invoked a command where, for log messages."""
    author = ctx.author
    location = f'guild {ctx.guild.id}' if ctx.guild is not None else 'DM'
    kind = 'slash' if ctx.interaction is not None else 'prefix'
    return f'{author} ({author.id}) in {location} [{kind}]'


def error_details(ctx: commands.Context, error: BaseException) -> Dict[str, Any]:
    """Return the values the log templates of the rules can use."""
    return {
        'origin': describe_context(ctx),
        'command': ctx.command.qualified_name if ctx.command else ctx.invoked_with,
        'invoked': ctx.invoked_with,
        'error': str(error) or type(error).__name__,
    }


def find_rule(error: BaseException) -> ErrorRule:
    """Return the rule for an (unwrapped) error, ``UNEXPECTED_ERROR`` for unknown ones."""
    return next((rule for rule in ERROR_RULES if isinstance(error, rule.error)), UNEXPECTED_ERROR)
