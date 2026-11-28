"""Feature flags that can be switched at runtime (in the web dashboard) and are saved to a JSON file."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from discord.ext import commands

from core.flag_store import FlagError, FlagSaveError, load_overrides, save_overrides

__all__ = ['COMMAND_FLAGS', 'FeatureDisabled', 'FeatureFlags', 'FlagDefinition', 'FlagError', 'FlagSaveError',
           'flag_definitions']


class FeatureDisabled(commands.CheckFailure):
    """Raised when a command is switched off by its feature flag."""

    def __init__(self, command: str):
        """Create the error for the disabled ``command``."""
        super().__init__(f'The `{command}` command is currently disabled.')
        self.command = command


@dataclass(frozen=True)
class FlagDefinition:
    """A feature flag with its default value."""

    name: str
    label: str
    description: str
    default: bool = True


COMMAND_FLAGS = ('list', 'stats', 'start', 'stop', 'restart', 'backup')


def flag_definitions(auto_stop_default: bool = False) -> List[FlagDefinition]:
    """All flags of the bot. The default of ``auto_stop`` comes from ``ENABLE_AUTO_STOP_SERVER``."""
    definitions = [FlagDefinition('auto_stop', 'Auto stop', 'Stop running servers without players periodically',
                                  auto_stop_default)]
    definitions += [FlagDefinition(f'command_{name}', f'{name} command', f'Allow the {name} command in Discord')
                    for name in COMMAND_FLAGS]
    return definitions


class FeatureFlags:
    """Current values of the feature flags. Values that differ from the defaults are saved in ``path``."""

    def __init__(self, definitions: List[FlagDefinition], path: Optional[str] = None):
        """Load the saved values. A missing or broken file is logged, so a bad file never stops the bot."""
        self._definitions = {definition.name: definition for definition in definitions}
        self._path = Path(path) if path else None
        self._overrides: Dict[str, bool] = load_overrides(self._path, self._definitions)

    def is_enabled(self, name: str) -> bool:
        """Return the current value of a flag. Unknown flags are enabled."""
        definition = self._definitions.get(name)
        if definition is None:
            return True
        return self._overrides.get(name, definition.default)

    def set(self, name: str, value: Any) -> None:
        """Change a flag and save it, or raise FlagError (and keep the old value) if that is not possible."""
        definition = self._definitions.get(name)
        if definition is None:
            raise FlagError(f'Unknown feature flag {name!r}')
        if not isinstance(value, bool):
            raise FlagError(f'Feature flag {name!r} must be true or false')

        overrides = {**self._overrides, name: value}
        if value == definition.default:
            del overrides[name]
        save_overrides(self._path, overrides)
        self._overrides = overrides

    def as_list(self) -> List[Dict[str, Any]]:
        """Describe all flags with their current values, for the dashboard."""
        return [{'name': definition.name, 'label': definition.label, 'description': definition.description,
                 'enabled': self.is_enabled(definition.name), 'default': definition.default}
                for definition in self._definitions.values()]
