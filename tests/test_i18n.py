from todo_sticky import i18n
from todo_sticky.store import Store
from todo_sticky.themes import THEMES


def test_every_string_has_both_languages():
    for key, entry in i18n.STRINGS.items():
        assert set(entry) == set(i18n.LANGUAGES), key
        assert all(entry.values()), key


def test_every_theme_has_a_name():
    for key in THEMES:
        assert f"theme_{key}" in i18n.STRINGS


def test_language_detection():
    assert i18n.language_from_locales(["zh-CN", "en-US"]) == "zh"
    assert i18n.language_from_locales(["zh_TW"]) == "zh"
    assert i18n.language_from_locales(["en-SG", "zh-CN"]) == "en"
    assert i18n.language_from_locales(["ja-JP"]) == "en"
    assert i18n.language_from_locales([]) == "en"


def test_resolve_setting():
    assert i18n.resolve(None, "zh") == "zh"
    assert i18n.resolve(None, "en") == "en"
    assert i18n.resolve("en", "zh") == "en"
    assert i18n.resolve("bogus", "zh") == "zh"


def test_format_and_switch():
    i18n.set_language("en")
    assert i18n.tr("open_count", n=3) == "3 open"
    i18n.set_language("zh")
    assert i18n.tr("open_count", n=3) == "3 项未完成"


def test_first_launch_tag_names_follow_language(tmp_path):
    s = Store(tmp_path / "a.json", default_tag_names=("Work", "Life"))
    assert [t["name"] for t in s.tags] == ["Work", "Life"]
    assert s.settings["language"] is None
