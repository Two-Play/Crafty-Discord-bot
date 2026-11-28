"""Reads typed values from environment variables."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping, Optional, Tuple

# Relative paths in the settings are resolved against the project directory (where .env lives),
# not the working directory, so the bot finds its files wherever it is started from.
BASE_DIR = Path(__file__).resolve().parent.parent

_TRUE_VALUES = {'1', 'true', 'yes', 'on'}

Env = Mapping[str, str]


class ConfigError(Exception):
    """Raised when the configuration is missing or invalid."""


def get_str(env: Env, *names: str, default: str = '') -> str:
    """Return the first non-empty value of the given variable names, or ``default``."""
    for name in names:
        value = env.get(name, '').strip()
        if value:
            return value
    return default


def get_list(env: Env, name: str) -> Tuple[str, ...]:
    """Return the lowercase items of a comma-separated variable."""
    return tuple(item.strip().lower() for item in get_str(env, name).split(',') if item.strip())


def get_bool(env: Env, name: str) -> bool:
    """Return whether the variable is set to a true value (1, true, yes, on)."""
    return get_str(env, name).lower() in _TRUE_VALUES


def get_int(env: Env, name: str, default: int) -> int:
    """Return the variable as an integer, ``default`` if it is not set, or raise ConfigError."""
    raw = get_str(env, name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f'{name} must be an integer, got {raw!r}') from exc


def resolve_path(value: str) -> str:
    """Return an absolute path, with relative paths resolved against ``BASE_DIR``."""
    path = Path(value).expanduser()
    return str(path if path.is_absolute() else BASE_DIR / path)


def get_path(env: Env, name: str, default: str = '') -> Optional[str]:
    """Return the variable (or ``default``) as an absolute path, or ``None`` if neither is set."""
    value = get_str(env, name, default=default)
    return resolve_path(value) if value else None


def require(condition: bool, message: str) -> None:
    """Raise ConfigError with ``message`` unless ``condition`` holds."""
    if not condition:
        raise ConfigError(message)
