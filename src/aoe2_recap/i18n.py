"""Language files for the report pages.

A language file is locales/<code>.json: a flat table of text keys. "_name" is the label shown in the
language menu and "_game_strings" is the game's string folder used for unit, building, civilization
and map names (e.g. "jp"). Files in the user's config folder (<config>/locales/) are read after the
bundled ones, so they can add a language or override single keys. Keys missing in a language fall
back to English in the page.
"""

import json
from functools import lru_cache
from importlib import resources

from .paths import CONFIG, CONFIG_FILE

DEFAULT = 'en'


@lru_cache(maxsize=1)
def locales():
    """code -> table of texts. English is always first."""
    out = {}
    bundled = sorted((f for f in (resources.files('aoe2_recap') / 'locales').iterdir() if f.name.endswith('.json')),
                     key=lambda f: f.name)
    extra = sorted((CONFIG_FILE.parent / 'locales').glob('*.json'))
    for f in [*bundled, *extra]:
        code = f.name[:-5]
        try:
            table = json.loads(f.read_text(encoding='utf-8'))
        except ValueError as e:
            raise SystemExit(f'cannot read language file {f}: {e}')
        out.setdefault(code, {}).update(table)
    return {DEFAULT: out.pop(DEFAULT), **out}


def game_folders():
    """code -> the game's string folder for names."""
    return {code: table.get('_game_strings', 'en') for code, table in locales().items()}


def default_lang():
    """The language a page opens in until the viewer picks another one (config: lang)."""
    lang = CONFIG.get('lang', DEFAULT)
    return lang if lang in locales() else DEFAULT


def page_script():
    """JavaScript constants for a page: all language tables and the default language."""
    blob = json.dumps(locales(), ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return f'const LOCALES = {blob}; const DEFAULT_LANG = {json.dumps(default_lang())};'
