from datetime import datetime, timedelta

import pytest

from todo_sticky import autostart
from todo_sticky.store import ALL_TAG, Store


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data.json")


def test_defaults_and_persistence(store, tmp_path):
    assert [t["name"] for t in store.tags] == ["工作", "生活"]
    work = store.tags[0]["id"]
    store.add_task("写论文", work)
    store.add_task("买菜")
    reloaded = Store(tmp_path / "data.json")
    assert [t["text"] for t in reloaded.tasks] == ["写论文", "买菜"]
    assert reloaded.tasks[0]["tag_id"] == work
    assert reloaded.tasks[1]["tag_id"] is None


def test_empty_text_rejected(store):
    with pytest.raises(ValueError):
        store.add_task("   ")
    with pytest.raises(ValueError):
        store.add_tag("")


def test_done_edit_delete(store):
    t = store.add_task("a")
    store.set_done(t["id"], True)
    store.update_text(t["id"], "b")
    assert store.task(t["id"])["done"] and store.task(t["id"])["text"] == "b"
    assert store.clear_done() == 1
    assert store.tasks == []


def test_filter_by_tag_and_hide_done(store):
    work = store.tags[0]["id"]
    a = store.add_task("a", work)
    store.add_task("b")
    store.set_done(a["id"], True)
    assert [t["text"] for t in store.visible_tasks(work)] == ["a"]
    assert [t["text"] for t in store.visible_tasks(work, hide_done=True)] == []
    assert len(list(store.visible_tasks(ALL_TAG))) == 2
    assert store.task_count(ALL_TAG) == 1  # open tasks only


def test_delete_tag_keeps_tasks(store):
    work = store.tags[0]["id"]
    t = store.add_task("a", work)
    store.set_setting("selected_tag", work)
    store.delete_tag(work)
    assert store.task(t["id"])["tag_id"] is None
    assert store.settings["selected_tag"] == ALL_TAG


def test_reorder_visible_subset_keeps_hidden_positions(store):
    work = store.tags[0]["id"]
    a = store.add_task("a", work)
    x = store.add_task("x")
    b = store.add_task("b", work)
    c = store.add_task("c", work)
    # In the "work" view the user drags c to the top: c, a, b
    store.reorder_visible([c["id"], a["id"], b["id"]])
    assert [t["text"] for t in store.tasks] == ["c", "x", "a", "b"]
    # stale id list is ignored
    store.reorder_visible([a["id"]])
    assert [t["text"] for t in store.tasks] == ["c", "x", "a", "b"]
    assert x in store.tasks


def test_reminders_fire_once_and_reset_on_new_due(store):
    now = datetime(2026, 12, 3, 18, 0)
    t = store.add_task("交报告", due=now - timedelta(minutes=1))
    later = store.add_task("明天的事", due=now + timedelta(days=1))
    done = store.add_task("已完成", due=now - timedelta(hours=1))
    store.set_done(done["id"], True)
    hits = store.pop_due_reminders(now)
    assert [h["id"] for h in hits] == [t["id"]]
    assert store.pop_due_reminders(now) == []
    store.set_due(t["id"], now + timedelta(minutes=5))
    assert store.pop_due_reminders(now + timedelta(minutes=5))[0]["id"] == t["id"]
    assert store.task(later["id"])["notified"] is False


def test_corrupt_file_is_moved_aside(tmp_path):
    p = tmp_path / "data.json"
    p.write_text("{not json", encoding="utf-8")
    s = Store(p)
    assert s.tasks == []
    assert (tmp_path / "data.broken.json").exists()


def test_autostart_command(tmp_path):
    exe = tmp_path / "python.exe"
    exe.write_text("")
    (tmp_path / "pythonw.exe").write_text("")
    script = tmp_path / "main.pyw"
    cmd = autostart.build_command(script, str(exe))
    assert cmd.startswith(f'"{tmp_path / "pythonw.exe"}"')
    assert cmd.endswith(f'"{script.resolve()}"')
