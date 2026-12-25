"""Locations of the game, the game's user folder, and this tool's config and data.

The config is $XDG_CONFIG_HOME/aoe2-recap/config.toml (default ~/.config/aoe2-recap/config.toml).
Logs and reports go to $XDG_DATA_HOME/aoe2-recap/ (default ~/.local/share/aoe2-recap/).
"""

import os
import sys
import tomllib
from pathlib import Path

APP = 'aoe2-recap'
DEFAULT_CONFIG = '''# aoe2-recap settings. Remove the leading # of a line to enable it.

# Language the report pages open in ("en", "ja", or any file in locales/). It can be switched in the page.
# lang = "en"

# Games shorter than this (minutes) are left out of the list
# min_listed_minutes = 5

# The game's data folder (the one that contains "resources").
# macOS:   "~/Library/Application Support/Steam/steamapps/common/AoE2DE/AgeOfEmpires2Data"
# Windows: "C:/Program Files (x86)/Steam/steamapps/common/AoE2DE"
# game_dir = ""

# Parent of the game's user folders (the Steam ID folder is below it)
# macOS:   "~/Library/Application Support/Feral Interactive/Age Of Empires II/VFS/User/Games/Age of Empires 2 DE"
# Windows: "~/Games/Age of Empires 2 DE"
# users_dir = ""

# Where logs and reports are kept (default: $XDG_DATA_HOME/aoe2-recap)
# data_dir = "~/.local/share/aoe2-recap"
'''


def _xdg(var, default):
    value = os.environ.get(var, '')
    return Path(value) if os.path.isabs(value) else Path.home() / default


CONFIG_FILE = _xdg('XDG_CONFIG_HOME', '.config') / APP / 'config.toml'


def load_config():
    """Read the config file. When there is none, write a template with every line commented out."""
    if not CONFIG_FILE.exists():
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(DEFAULT_CONFIG, encoding='utf-8')
    try:
        return tomllib.loads(CONFIG_FILE.read_text(encoding='utf-8'))
    except tomllib.TOMLDecodeError as e:
        raise SystemExit(f'cannot read the config file {CONFIG_FILE}: {e}')


CONFIG = load_config()


def _dir(key, default):
    return Path(CONFIG[key]).expanduser() if key in CONFIG else default


WINDOWS = sys.platform == 'win32'
if WINDOWS:  # not verified on a real Windows machine; set game_dir / users_dir in the config when they differ
    _GAME = Path('C:/Program Files (x86)/Steam/steamapps/common/AoE2DE')
    _USERS = Path.home() / 'Games/Age of Empires 2 DE'
else:
    _GAME = Path.home() / 'Library/Application Support/Steam/steamapps/common/AoE2DE/AgeOfEmpires2Data'
    _USERS = (Path.home() / 'Library/Application Support/Feral Interactive/Age Of Empires II'
              / 'VFS/User/Games/Age of Empires 2 DE')
GAME = _dir('game_dir', _GAME)
USERS = _dir('users_dir', _USERS)
DATA = _dir('data_dir', _xdg('XDG_DATA_HOME', '.local/share') / APP)
LOGS = DATA / 'logs'    # one log per game; the original files are moved to logs/raw
OUT = DATA / 'reports'  # reports and the list (can be rebuilt from logs)
MIN_LISTED_MS = CONFIG.get('min_listed_minutes', 5) * 60 * 1000
XS_SOURCE = Path(__file__).resolve().parent / 'a2log.xs'
MOD_NAME = 'A2LOG Recorder'  # the data mod that records games on standard maps


def user_dir():
    """The user folder named by a Steam ID (the one that has savegame)."""
    if not USERS.is_dir():
        raise SystemExit(f'game user folders not found: {USERS}')
    found = [d for d in sorted(USERS.iterdir()) if d.name.isdigit() and d.name != '0' and (d / 'savegame').is_dir()]
    if not found:
        raise SystemExit(f'no user folder found in: {USERS}')
    return found[0]
