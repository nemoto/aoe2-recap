import json

import pytest

from aoe2_recap import i18n


@pytest.fixture
def fresh_locales():
    """locales() is cached; tests that change its inputs start and end with an empty cache."""
    i18n.locales.cache_clear()
    yield
    i18n.locales.cache_clear()


def test_locales_bundled_languages_have_the_same_keys(fresh_locales):
    """E01 AC-5-1: English and Japanese define the same keys."""
    tables = i18n.locales()

    assert sorted(tables['ja']) == sorted(tables['en'])


def test_locales_name_their_label_and_game_string_folder(fresh_locales):
    """E01 AC-5-1: each language file has a menu label and the game's string folder."""
    tables = i18n.locales()

    assert [(c, t['_name'], t['_game_strings']) for c, t in tables.items()] == [('en', 'English', 'en'), ('ja', '日本語', 'jp')]


@pytest.mark.parametrize('config, expected', [({}, 'en'), ({'lang': 'ja'}, 'ja'), ({'lang': 'xx'}, 'en')])
def test_default_lang_follows_the_config_and_falls_back_to_english(fresh_locales, monkeypatch, config, expected):
    """E01 AC-5-2: English by default, the config value when a file exists, English otherwise."""
    monkeypatch.setattr(i18n, 'CONFIG', config)

    assert i18n.default_lang() == expected


def test_locales_reads_language_files_from_the_config_folder(fresh_locales, monkeypatch, tmp_path):
    """E01 AC-5-3: a user file adds a language, or overrides single keys of a bundled one."""
    user = tmp_path / 'locales'
    user.mkdir()
    (user / 'de.json').write_text(json.dumps({'_name': 'Deutsch', 'play': 'Los'}), encoding='utf-8')
    (user / 'ja.json').write_text(json.dumps({'play': 'X'}), encoding='utf-8')
    monkeypatch.setattr(i18n, 'CONFIG_FILE', tmp_path / 'config.toml')

    tables = i18n.locales()

    assert list(tables) == ['en', 'ja', 'de']
    assert (tables['de']['play'], tables['ja']['play'], tables['ja']['fit']) == ('Los', 'X', '全体')
    assert i18n.game_folders() == {'en': 'en', 'ja': 'jp', 'de': 'en'}
