"""Configuration of the bot, loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List, Mapping, Optional, Tuple

from core.env import (BASE_DIR, ConfigError, Env, get_bool, get_int, get_list, get_path, get_str, require,
                      resolve_path)

DEFAULT_AUTO_STOP_INTERVAL = 1800  # seconds (30 minutes)
DEFAULT_LOG_LEVEL = 'INFO'
DEFAULT_WEB_HOST = '127.0.0.1'
DEFAULT_WEB_PORT = 8080
DEFAULT_FLAGS_FILE = 'data/feature_flags.json'
LOG_LEVELS = ('DEBUG', 'INFO', 'WARNING', 'ERROR')

__all__ = ['BASE_DIR', 'ConfigError', 'LOG_LEVELS', 'Settings']


def _missing_variables(env: Env, has_crafty_login: bool) -> List[str]:
    """Return the required variables that are not set."""
    missing = [name for name in ('SERVER_URL', 'DISCORD_TOKEN') if not get_str(env, name)]
    if not has_crafty_login:
        missing.append('CRAFTY_TOKEN (or CRAFTY_USERNAME and CRAFTY_PASSWORD)')
    return missing


@dataclass(frozen=True)
class Settings:  # pylint: disable=too-many-instance-attributes
    """Settings of the bot. Secrets are excluded from ``repr``, so the settings can be logged safely."""

    server_url: str
    discord_token: str = field(repr=False)
    crafty_token: str = field(default='', repr=False)
    crafty_username: str = ''
    crafty_password: str = field(default='', repr=False)
    guild_id: Optional[int] = None
    auto_stop_enabled: bool = False
    auto_stop_interval: int = DEFAULT_AUTO_STOP_INTERVAL
    verify_ssl: bool = False
    log_level: str = DEFAULT_LOG_LEVEL
    log_file: Optional[str] = None
    web_enabled: bool = False
    web_host: str = DEFAULT_WEB_HOST
    web_port: int = DEFAULT_WEB_PORT
    web_password: str = field(default='', repr=False)
    web_allowed_hosts: Tuple[str, ...] = ()
    flags_file: str = resolve_path(DEFAULT_FLAGS_FILE)

    @classmethod
    def from_env(cls, env: Optional[Mapping[str, str]] = None) -> Settings:
        """Build the settings from environment variables (``os.environ`` by default), or raise ConfigError."""
        # Required are SERVER_URL, DISCORD_TOKEN and either CRAFTY_TOKEN or CRAFTY_USERNAME and
        # CRAFTY_PASSWORD (the legacy names USERNAME and PASSWORD are accepted as well).
        env = os.environ if env is None else env
        crafty_token = get_str(env, 'CRAFTY_TOKEN')
        username = get_str(env, 'CRAFTY_USERNAME', 'USERNAME')
        password = get_str(env, 'CRAFTY_PASSWORD', 'PASSWORD')
        missing = _missing_variables(env, bool(crafty_token or (username and password)))
        require(not missing, 'Missing environment variables: ' + ', '.join(missing))

        auto_stop_interval = get_int(env, 'AUTO_STOP_SLEEP_TIME', DEFAULT_AUTO_STOP_INTERVAL)
        require(auto_stop_interval > 0, 'AUTO_STOP_SLEEP_TIME must be greater than 0')
        log_level = get_str(env, 'LOG_LEVEL', default=DEFAULT_LOG_LEVEL).upper()
        require(log_level in LOG_LEVELS, f"LOG_LEVEL must be one of {', '.join(LOG_LEVELS)}, got {log_level!r}")
        web_port = get_int(env, 'WEB_PORT', DEFAULT_WEB_PORT)
        require(0 < web_port < 65536, 'WEB_PORT must be between 1 and 65535')

        return cls(
            server_url=get_str(env, 'SERVER_URL').rstrip('/'),
            discord_token=get_str(env, 'DISCORD_TOKEN'),
            crafty_token=crafty_token,
            crafty_username=username,
            crafty_password=password,
            guild_id=get_int(env, 'GUILD_ID', 0) or None,
            auto_stop_enabled=get_bool(env, 'ENABLE_AUTO_STOP_SERVER'),
            auto_stop_interval=auto_stop_interval,
            verify_ssl=get_bool(env, 'CRAFTY_VERIFY_SSL'),
            log_level=log_level,
            log_file=get_path(env, 'LOG_FILE'),
            web_enabled=get_bool(env, 'WEB_ENABLED'),
            web_host=get_str(env, 'WEB_HOST', default=DEFAULT_WEB_HOST),
            web_port=web_port,
            web_password=get_str(env, 'WEB_PASSWORD'),
            web_allowed_hosts=get_list(env, 'WEB_ALLOWED_HOSTS'),
            flags_file=get_path(env, 'FLAGS_FILE', default=DEFAULT_FLAGS_FILE),
        )
