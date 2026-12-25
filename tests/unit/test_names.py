import json

import pytest

from aoe2_recap import names

KNIGHT, STABLE = 38, 101


def _strings(root, folder, lines):
    path = root / folder / 'strings/key-value'
    path.mkdir(parents=True)
    (path / 'key-value-strings-utf8.txt').write_text('\n'.join(lines), encoding='utf-8')


@pytest.fixture
def game(tmp_path, monkeypatch):
    """A tiny copy of the game's string files and one tech tree."""
    _strings(tmp_path, 'en', ['// comment', '5001 "Knight"', '5002 "Stable"', '90001 "Knight"'])
    _strings(tmp_path, 'jp', ['5001 "騎士"', '5002 "騎兵育成所"', '90001 "ナイト"'])
    trees = tmp_path / '_common/dat/CivTechTrees'
    trees.mkdir(parents=True)
    (trees / 'FRANKS.json').write_text(json.dumps({
        'civ_techs_units': [{'Node ID': KNIGHT, 'Use Type': 'Unit', 'Building ID': STABLE, 'Name String ID': 5001, 'Name': 'Knight'}],
        'civ_techs_buildings': [{'Node ID': STABLE, 'Name String ID': 5002, 'Name': 'Stable'}],
    }), encoding='utf-8')
    monkeypatch.setattr(names, 'RESOURCES', tmp_path)
    caches = (names._main_strings, names._all_strings, names._table, names.tree)
    for cache in caches:
        cache.cache_clear()
    yield tmp_path
    for cache in caches:
        cache.cache_clear()


def test_translate_matches_string_numbers_and_prefers_object_names(game):
    """E01 AC-5-4: of two numbers with the same English text, the one in the object name range wins."""
    assert names.translate('Knight', 'jp') == '騎士'


def test_translate_returns_unknown_names_unchanged(game):
    """E01 AC-5-4: a name that is not in the string files."""
    assert names.translate('Flying Dutchman', 'jp') == 'Flying Dutchman'


def test_translate_to_english_is_the_name_itself(game):
    """E01 AC-5-4: English needs no lookup."""
    assert names.translate('Knight', 'en') == 'Knight'


def test_translate_without_the_language_folder_returns_the_name(game):
    """E01 AC-5-4: a game language that is not installed."""
    assert names.translate('Knight', 'ko') == 'Knight'


def test_tree_name_uses_the_string_number_of_the_tech_tree(game):
    """E01 AC-5-4: objects missing from the name table take their name from the tech tree."""
    assert (names.tree_name(KNIGHT, False, 'jp'), names.tree_name(STABLE, True, 'en')) == ('騎士', 'Stable')


def test_tree_name_is_none_for_objects_outside_the_tech_tree(game):
    assert names.tree_name(9999, False, 'jp') is None


def test_unit_slot_takes_the_section_from_the_training_building(game):
    stable_section, first_in_tree = 3, 0

    assert names.unit_slot(KNIGHT, 'h') == [stable_section, first_in_tree]


def test_unit_slot_falls_back_to_the_shape(game):
    archery_section, last = 2, 9999

    assert names.unit_slot(9999, 'a') == [archery_section, last]
