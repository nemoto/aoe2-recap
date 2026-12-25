"""Keeps the tests away from the real config, data and game folders.

aoe2_recap.paths reads the config when it is imported, so the folders are redirected here,
before any test module imports the package.
"""

import os
import tempfile
from pathlib import Path

_ROOT = Path(tempfile.mkdtemp(prefix='aoe2-recap-test-'))
os.environ['XDG_CONFIG_HOME'] = str(_ROOT / 'config')
os.environ['XDG_DATA_HOME'] = str(_ROOT / 'data')
_CONFIG = _ROOT / 'config' / 'aoe2-recap' / 'config.toml'
_CONFIG.parent.mkdir(parents=True)
_CONFIG.write_text(f'game_dir = "{(_ROOT / "game").as_posix()}"\nusers_dir = "{(_ROOT / "users").as_posix()}"\n', encoding='utf-8')
