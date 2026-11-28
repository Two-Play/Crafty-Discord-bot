"""Reads and writes the feature flags that differ from their defaults (a JSON object of booleans)."""

from __future__ import annotations

import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Any, Container, Dict, Mapping, Optional

logger = logging.getLogger(__name__)


class FlagError(Exception):
    """Raised when a flag is unknown, gets an invalid value or can't be saved."""


class FlagSaveError(FlagError):
    """Raised when the flags can't be written to the flag file."""


def _read(path: Path) -> Optional[Dict[str, Any]]:
    """Return the JSON object in the file, or log why there is none and return None."""
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        logger.error('Cannot read the feature flags from %s, using the defaults: %s', path, exc)
        return None
    if not isinstance(data, dict):
        logger.error('Feature flag file %s does not contain an object, using the defaults', path)
        return None
    return data


def _is_valid(name: str, value: Any, known: Container[str], path: Path) -> bool:
    if name in known and isinstance(value, bool):
        return True
    logger.warning('Ignoring invalid feature flag %r=%r in %s', name, value, path)
    return False


def load_overrides(path: Optional[Path], known: Container[str]) -> Dict[str, bool]:
    """Return the saved values of the ``known`` flags. A missing or broken file means no saved values."""
    if path is None or not path.exists():
        return {}
    data = _read(path) or {}
    overrides = {name: value for name, value in data.items() if _is_valid(name, value, known, path)}
    logger.info('Loaded %d feature flag(s) from %s', len(overrides), path)
    return overrides


def save_overrides(path: Optional[Path], overrides: Mapping[str, bool]) -> None:
    """Write the values to the file (nothing without a path), or raise FlagSaveError."""
    if path is None:
        return
    # Write to a temporary file and rename it, so a crash never leaves a half-written file.
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix='.flags-', suffix='.json')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as file:
                json.dump(dict(sorted(overrides.items())), file, indent=2)
            os.replace(tmp_name, path)
        except BaseException:
            os.unlink(tmp_name)
            raise
    except OSError as exc:
        raise FlagSaveError(f'Cannot save the feature flags to {path}: {exc}') from exc
