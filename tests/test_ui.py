"""Offscreen smoke tests for the window. Windows-only behaviour (tray toast, registry) is not covered."""
import os
from datetime import datetime, timedelta

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from todo_sticky.store import ALL_TAG, Store
from todo_sticky.ui import ROLE_ID, ROLE_OVERDUE, StickyWindow


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def win(app, tmp_path):
    store = Store(tmp_path / "data.json")
    store.settings["language"] = "zh"
    w = StickyWindow(store)
    w.show()
    app.processEvents()
    yield w
    w.close()


def texts(w):
    return [w.task_list.item(i).text() for i in range(w.task_list.count())]


def test_add_via_input(win, app):
    win.input.setText("写周报")
    win.add_task_from_input()
    assert texts(win) == ["写周报"]
    assert win.count_label.text() == "1 项未完成"


def test_check_item_marks_done(win, app):
    win.store.add_task("a")
    win.refresh_tasks()
    win.task_list.item(0).setCheckState(Qt.Checked)
    app.processEvents()
    assert win.store.tasks[0]["done"] is True
    assert win.task_list.item(0).font().strikeOut()


def test_tag_filter_and_new_task_goes_to_tag(win, app):
    work = win.store.tags[0]["id"]
    win.store.add_task("其他")
    win.tag_list.setCurrentRow(1)  # 工作
    app.processEvents()
    assert win.current_tag == work
    assert texts(win) == []
    win.input.setText("组会")
    win.add_task_from_input()
    assert texts(win) == ["组会"]
    assert win.store.tasks[-1]["tag_id"] == work
    win.tag_list.setCurrentRow(0)
    app.processEvents()
    assert win.current_tag == ALL_TAG and len(texts(win)) == 2


def test_drag_reorder_updates_store(win, app):
    for s in "abc":
        win.store.add_task(s)
    win.refresh_tasks()
    model = win.task_list.model()
    # move row 2 (c) to the top, as a drag would
    model.moveRow(model.index(0, 0).parent(), 2, model.index(0, 0).parent(), 0)
    app.processEvents()
    assert [t["text"] for t in win.store.tasks] == ["c", "a", "b"]


def test_reminder_and_overdue(win, app):
    t = win.store.add_task("到期了", due=datetime.now() - timedelta(minutes=1))
    hits = win.check_reminders()
    assert [h["id"] for h in hits] == [t["id"]]
    assert win.task_list.item(0).data(ROLE_OVERDUE) is True
    assert win.check_reminders() == []


def test_theme_opacity_pin(win, app):
    win.set_theme("dark")
    assert win.store.settings["theme"] == "dark"
    win.set_opacity(0.8)
    assert abs(win.windowOpacity() - 0.8) < 0.02
    win.pin_btn.setChecked(False)
    app.processEvents()
    assert not (win.windowFlags() & Qt.WindowStaysOnTopHint)
    win.pin_btn.setChecked(True)
    app.processEvents()
    assert win.windowFlags() & Qt.WindowStaysOnTopHint


def test_inline_edit_text(win, app):
    win.store.add_task("旧")
    win.refresh_tasks()
    win.task_list.item(0).setText("新")
    app.processEvents()
    assert win.store.tasks[0]["text"] == "新"


def test_switch_language_live(win, app):
    win.store.add_task("写论文")
    win.refresh_tasks()
    win.set_language("en")
    assert win.input.placeholderText() == "Add a task, press Enter"
    assert win.count_label.text() == "1 open"
    assert win.tag_list.item(0).text().startswith("All")
    assert win.title.text() == "To-Do · All"
    menu_titles = [a.text() for a in win.menu_btn.menu().actions() if a.text()]
    assert "Theme" in menu_titles and "Opacity" in menu_titles
    assert texts(win) == ["写论文"]  # user content is not translated
    win.set_language("zh")
    assert win.count_label.text() == "1 项未完成"
    assert win.store.settings["language"] == "zh"


def test_follow_system_setting_is_saved(win, app):
    win.set_language(None)
    assert win.store.settings["language"] is None
    assert Store(win.store.path).settings["language"] is None
