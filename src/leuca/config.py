"""Config file and personal-best storage.

The config file (TOML) holds default values for the command-line flags,
using the long flag names, e.g.::

    timestep = 80
    snake-color = "cyan"

The personal best is kept in a separate state file, so that the game never
rewrites (and thus never clobbers the comments in) a hand-edited config file.
"""

import os
import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


class ConfigError(Exception):
    pass


def _xdg_dir(env_var, fallback):
    base = os.environ.get(env_var)
    # Per the XDG spec, ignore relative paths.
    if base and os.path.isabs(base):
        return Path(base)
    return Path.home() / fallback


def default_config_path():
    return _xdg_dir("XDG_CONFIG_HOME", ".config") / "leuca" / "config.toml"


def best_score_path():
    return _xdg_dir("XDG_STATE_HOME", ".local/state") / "leuca" / "best"


def load_config(path):
    """Return the config file's contents as a dict.

    A missing file gives an empty dict.  Raise ConfigError if it can't be
    read or parsed.
    """
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except FileNotFoundError:
        return {}
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise ConfigError(f"{path}: {e}") from e


def load_best():
    """Return the saved personal best, or 0 if there isn't a valid one."""
    try:
        return max(0, int(best_score_path().read_text().strip()))
    except (OSError, ValueError):
        return 0


def save_best(score):
    """Save the personal best.  Failures are ignored; it's not worth
    interrupting the game for."""
    path = best_score_path()
    tmp = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(f"{score}\n")
        os.replace(tmp, path)
    except OSError:
        pass
