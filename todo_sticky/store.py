"""Data model and JSON persistence. No Qt dependency, so it is easy to test."""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional

ALL_TAG = "__all__"

DEFAULT_SETTINGS = {
    "always_on_top": True,
    "opacity": 0.95,
    "theme": "yellow",
    "geometry": None,          # [x, y, w, h]
    "selected_tag": ALL_TAG,
    "sidebar_visible": True,
    "hide_done": False,
    "language": None,          # None = follow Windows, or "zh" / "en"
}

TAG_COLORS = ["#e57373", "#64b5f6", "#81c784", "#ffb74d", "#ba68c8", "#4db6ac", "#f06292", "#a1887f"]


def default_data_dir() -> Path:
    base = os.environ.get("APPDATA") or os.path.join(Path.home(), ".config")
    return Path(base) / "TodoSticky"


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


def _parse_dt(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


class Store:
    def __init__(self, path: Optional[Path] = None, default_tag_names: tuple = ("工作", "生活")):
        self.path = Path(path) if path else default_data_dir() / "data.json"
        self._default_tag_names = default_tag_names
        self.tags: list[dict] = []
        self.tasks: list[dict] = []
        self.settings: dict = dict(DEFAULT_SETTINGS)
        self.load()

    # ---------- persistence ----------
    def load(self) -> None:
        if not self.path.exists():
            self.tags = [
                {"id": _new_id(), "name": name, "color": TAG_COLORS[(i + 1) % len(TAG_COLORS)]}
                for i, name in enumerate(self._default_tag_names)
            ]
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            # Keep the broken file for manual recovery, start fresh.
            try:
                self.path.replace(self.path.with_suffix(".broken.json"))
            except OSError:
                pass
            return
        self.tags = list(data.get("tags", []))
        self.tasks = list(data.get("tasks", []))
        self.settings = {**DEFAULT_SETTINGS, **data.get("settings", {})}

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": 1, "tags": self.tags, "tasks": self.tasks, "settings": self.settings}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    # ---------- tags ----------
    def tag(self, tag_id: Optional[str]) -> Optional[dict]:
        return next((t for t in self.tags if t["id"] == tag_id), None)

    def add_tag(self, name: str) -> dict:
        name = name.strip()
        if not name:
            raise ValueError("tag name is empty")
        color = TAG_COLORS[len(self.tags) % len(TAG_COLORS)]
        tag = {"id": _new_id(), "name": name, "color": color}
        self.tags.append(tag)
        self.save()
        return tag

    def rename_tag(self, tag_id: str, name: str) -> None:
        tag = self.tag(tag_id)
        if tag and name.strip():
            tag["name"] = name.strip()
            self.save()

    def set_tag_color(self, tag_id: str, color: str) -> None:
        tag = self.tag(tag_id)
        if tag:
            tag["color"] = color
            self.save()

    def delete_tag(self, tag_id: str) -> None:
        """Remove a tag. Its tasks are kept and become untagged."""
        self.tags = [t for t in self.tags if t["id"] != tag_id]
        for task in self.tasks:
            if task.get("tag_id") == tag_id:
                task["tag_id"] = None
        if self.settings.get("selected_tag") == tag_id:
            self.settings["selected_tag"] = ALL_TAG
        self.save()

    def task_count(self, tag_id: str, include_done: bool = False) -> int:
        return sum(1 for t in self.visible_tasks(tag_id, hide_done=not include_done))

    # ---------- tasks ----------
    def task(self, task_id: str) -> Optional[dict]:
        return next((t for t in self.tasks if t["id"] == task_id), None)

    def add_task(self, text: str, tag_id: Optional[str] = None, due: Optional[datetime] = None) -> dict:
        text = text.strip()
        if not text:
            raise ValueError("task text is empty")
        if tag_id == ALL_TAG:
            tag_id = None
        task = {
            "id": _new_id(),
            "text": text,
            "done": False,
            "tag_id": tag_id,
            "due": due.isoformat(timespec="minutes") if due else None,
            "notified": False,
            "created": datetime.now().isoformat(timespec="seconds"),
        }
        self.tasks.append(task)
        self.save()
        return task

    def update_text(self, task_id: str, text: str) -> None:
        task = self.task(task_id)
        if task and text.strip():
            task["text"] = text.strip()
            self.save()

    def set_done(self, task_id: str, done: bool) -> None:
        task = self.task(task_id)
        if task and task["done"] != done:
            task["done"] = done
            self.save()

    def set_tag(self, task_id: str, tag_id: Optional[str]) -> None:
        task = self.task(task_id)
        if task:
            task["tag_id"] = None if tag_id == ALL_TAG else tag_id
            self.save()

    def set_due(self, task_id: str, due: Optional[datetime]) -> None:
        task = self.task(task_id)
        if task:
            task["due"] = due.isoformat(timespec="minutes") if due else None
            task["notified"] = False
            self.save()

    def delete_task(self, task_id: str) -> None:
        self.tasks = [t for t in self.tasks if t["id"] != task_id]
        self.save()

    def clear_done(self, tag_id: str = ALL_TAG) -> int:
        before = len(self.tasks)
        self.tasks = [t for t in self.tasks if not (t["done"] and (tag_id == ALL_TAG or t.get("tag_id") == tag_id))]
        removed = before - len(self.tasks)
        if removed:
            self.save()
        return removed

    def visible_tasks(self, tag_id: str = ALL_TAG, hide_done: bool = False) -> Iterable[dict]:
        for t in self.tasks:
            if tag_id != ALL_TAG and t.get("tag_id") != tag_id:
                continue
            if hide_done and t["done"]:
                continue
            yield t

    def reorder_visible(self, ordered_ids: list[str]) -> None:
        """Apply a new order for a filtered subset of tasks.

        The tasks in ``ordered_ids`` keep the positions (slots) they already
        occupy in the full list, but fill those slots in the new order. Tasks
        that are not visible stay where they are.
        """
        id_set = set(ordered_ids)
        slots = [i for i, t in enumerate(self.tasks) if t["id"] in id_set]
        if len(slots) != len(ordered_ids):
            return  # stale view; ignore
        by_id = {t["id"]: t for t in self.tasks}
        for slot, task_id in zip(slots, ordered_ids):
            self.tasks[slot] = by_id[task_id]
        self.save()

    # ---------- reminders ----------
    @staticmethod
    def due_of(task: dict) -> Optional[datetime]:
        return _parse_dt(task.get("due"))

    def pop_due_reminders(self, now: Optional[datetime] = None) -> list[dict]:
        """Return tasks that are due and not yet notified, and mark them notified."""
        now = now or datetime.now()
        hits = []
        for t in self.tasks:
            due = self.due_of(t)
            if due and not t["done"] and not t.get("notified") and due <= now:
                t["notified"] = True
                hits.append(t)
        if hits:
            self.save()
        return hits

    # ---------- settings ----------
    def set_setting(self, key: str, value) -> None:
        self.settings[key] = value
        self.save()
