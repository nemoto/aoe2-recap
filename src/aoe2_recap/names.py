"""Localized names of units, buildings, civilizations and maps.

The names come from the string files shipped with the game (one folder per language).
English and localized files are matched by string number. When the game is not found,
the English name is returned as is.
"""

import json
import re
from functools import lru_cache

from .paths import GAME

RESOURCES = GAME / 'resources'
_LINE = re.compile(r'^(\d+)\s+"(.*)"\s*$')
_MAIN = 'key-value-strings-utf8.txt'
# When one English name appears under several numbers, prefer these ranges
# (object names, technology names, civilization and map names)
_PREFERRED = ((5000, 5999), (7000, 7999), (10000, 10999))

# Sections of the breakdown table, decided by the building that trains the unit (from the tech tree).
# 0 town center, 1 barracks, 2 archery range, 3 stable, 4 siege workshop, 5 castle, 6 monastery, 7 dock, 8 other
_GROUP_OF_BUILDING = {109: 0, 12: 1, 87: 2, 101: 3, 49: 4, 82: 5, 1251: 5, 1665: 5, 104: 6, 1806: 6, 45: 7, 2172: 7, 2119: 7}
_GROUP_OF_SHAPE = {'v': 0, 'i': 1, 'a': 2, 'h': 3, 'g': 4, 'm': 6, 'n': 7}


def _read(path):
    out = {}
    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        m = _LINE.match(line)
        if m:
            out[int(m.group(1))] = m.group(2)
    return out


@lru_cache(maxsize=None)
def _main_strings(folder):
    """The main string file of a game language folder: number -> text."""
    path = RESOURCES / folder / 'strings/key-value' / _MAIN
    return _read(path) if path.exists() else {}


@lru_cache(maxsize=None)
def _all_strings(folder):
    """Every string file of a game language folder (one per expansion): number -> text."""
    out = {}
    for path in sorted((RESOURCES / folder / 'strings/key-value').glob('*utf8.txt')):
        for number, text in _read(path).items():
            out.setdefault(number, text)
    return out


def _rank(number):
    for i, (lo, hi) in enumerate(_PREFERRED):
        if lo <= number <= hi:
            return i
    return len(_PREFERRED)


@lru_cache(maxsize=None)
def _table(folder):
    en, loc = _main_strings('en'), _main_strings(folder)
    best = {}
    for number, text in en.items():
        if number not in loc or not text:
            continue
        key = (_rank(number), number)
        if text not in best or key < best[text][0]:
            best[text] = (key, loc[number])
    return {text: v[1] for text, v in best.items()}


def translate(name, folder):
    """English name -> name in the game language folder (e.g. 'jp'). Unknown names are returned as is."""
    if folder == 'en':
        return name
    return _table(folder).get(name, name)


@lru_cache(maxsize=1)
def tree():
    """From the game's tech trees (one per civilization): unit and building number -> (section, order, string number, English name)."""
    units, buildings = {}, {}
    for path in sorted((RESOURCES / '_common/dat/CivTechTrees').glob('*.json')):
        try:
            data = json.loads(path.read_text(encoding='utf-8-sig'))
        except ValueError:
            continue
        for i, x in enumerate(data.get('civ_techs_units', [])):
            if x.get('Use Type') == 'Unit':
                # Keep the trebuchet at the top of the castle section, so rows do not shift
                # with the number of unique units (331 packed, 42 unpacked)
                order = -1 if x['Node ID'] in (331, 42) else i
                units.setdefault(x['Node ID'], (_GROUP_OF_BUILDING.get(x.get('Building ID'), 8), order,
                                                x.get('Name String ID'), x.get('Name', '')))
        for i, x in enumerate(data.get('civ_techs_buildings', [])):
            buildings.setdefault(x['Node ID'], (0, i, x.get('Name String ID'), x.get('Name', '')))
    return units, buildings


def unit_slot(obj, shape):
    """(section, order) of a unit. Units missing from the tech tree get a section from their shape."""
    hit = tree()[0].get(obj)
    return [hit[0], hit[1]] if hit else [_GROUP_OF_SHAPE.get(shape, 8), 9999]


def tree_name(obj, building, folder):
    """Name of a unit or building taken from the tech tree, in the game language folder. None when not in the tree."""
    hit = tree()[1 if building else 0].get(obj)
    if not hit:
        return None
    name = _all_strings(folder).get(hit[2]) or translate(hit[3], folder)
    return name.replace('\\n', '')
