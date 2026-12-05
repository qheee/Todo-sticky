"""PySide6 user interface for the sticky to-do note."""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QDateTime, QLocale, QPoint, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QBrush, QColor, QFont, QIcon, QKeySequence, QPainter, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QColorDialog, QDateTimeEdit, QDialog, QDialogButtonBox, QFrame,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QMessageBox,
    QPushButton, QSizeGrip, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QSystemTrayIcon,
    QToolButton, QVBoxLayout, QWidget,
)

from . import autostart, i18n
from .i18n import tr
from .store import ALL_TAG, Store
from .themes import THEMES, colors, stylesheet

ROLE_ID = Qt.UserRole
ROLE_DUE = Qt.UserRole + 1
ROLE_TAGCOLOR = Qt.UserRole + 2
ROLE_OVERDUE = Qt.UserRole + 3

OPACITIES = [1.0, 0.95, 0.9, 0.8, 0.7, 0.6]


def make_icon(color: str = "#f2c94c") -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor(color))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(6, 6, 52, 52, 10, 10)
    p.setPen(QColor("#5a4a00"))
    f = QFont()
    f.setPixelSize(34)
    f.setBold(True)
    p.setFont(f)
    p.drawText(QRect(6, 4, 52, 52), Qt.AlignCenter, "✓")
    p.end()
    return QIcon(pm)


def system_language() -> str:
    return i18n.language_from_locales(QLocale.system().uiLanguages())


def fmt_due(due: datetime, now: datetime) -> str:
    if due.date() == now.date():
        return tr("today", time=f"{due:%H:%M}")
    if due.date() == (now + timedelta(days=1)).date():
        return tr("tomorrow", time=f"{due:%H:%M}")
    if due.year == now.year:
        return f"{due:%m-%d %H:%M}"
    return f"{due:%Y-%m-%d}"


class TaskDelegate(QStyledItemDelegate):
    """Draws a tag color bar on the left and the due time on the right."""

    def __init__(self, window: "StickyWindow"):
        super().__init__(window)
        self.window = window

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        due_text = index.data(ROLE_DUE) or ""
        tag_color = index.data(ROLE_TAGCOLOR)
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        fm = opt.fontMetrics
        due_w = fm.horizontalAdvance(due_text) + 12 if due_text else 0
        opt.rect = option.rect.adjusted(6, 0, -due_w, 0)
        # Background across the full row, then content in the narrowed rect.
        style = opt.widget.style() if opt.widget else QApplication.style()
        bg = QStyleOptionViewItem(option)
        self.initStyleOption(bg, index)
        bg.text = ""
        bg.features &= ~QStyleOptionViewItem.HasCheckIndicator
        style.drawControl(QStyle.CE_ItemViewItem, bg, painter, opt.widget)
        opt.backgroundBrush = QBrush(Qt.NoBrush)
        opt.state &= ~(QStyle.State_Selected | QStyle.State_MouseOver)
        style.drawControl(QStyle.CE_ItemViewItem, opt, painter, opt.widget)
        painter.save()
        if tag_color:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(tag_color))
            r = option.rect
            painter.drawRoundedRect(r.left() + 1, r.top() + 6, 3, r.height() - 12, 1.5, 1.5)
        if due_text:
            c = colors(self.window.store.settings["theme"])
            painter.setPen(QColor("#d64545") if index.data(ROLE_OVERDUE) else QColor(c["muted"]))
            f = QFont(opt.font)
            f.setStrikeOut(False)
            f.setPointSizeF(max(f.pointSizeF() - 1.5, 7))
            painter.setFont(f)
            r = option.rect.adjusted(0, 0, -6, 0)
            painter.drawText(r, Qt.AlignRight | Qt.AlignVCenter, due_text)
        painter.restore()

    def sizeHint(self, option, index) -> QSize:
        s = super().sizeHint(option, index)
        return QSize(s.width(), max(s.height(), 30))


class DueDialog(QDialog):
    def __init__(self, parent: QWidget, current: Optional[datetime]):
        super().__init__(parent)
        self.setWindowTitle(tr("due_title"))
        self.result_due: Optional[datetime] = current
        self.cleared = False
        now = datetime.now().replace(second=0, microsecond=0)
        start = current or (now + timedelta(hours=1))
        self.edit = QDateTimeEdit(QDateTime(start))
        self.edit.setCalendarPopup(True)
        self.edit.setDisplayFormat("yyyy-MM-dd HH:mm")

        quick = QHBoxLayout()
        tonight = now.replace(hour=20, minute=0)
        if tonight <= now:
            tonight += timedelta(days=1)
        presets = [
            (tr("in_1_hour"), now + timedelta(hours=1)),
            (tr("tonight"), tonight),
            (tr("tomorrow_morning"), (now + timedelta(days=1)).replace(hour=9, minute=0)),
        ]
        for label, dt in presets:
            b = QPushButton(label)
            b.clicked.connect(lambda _=False, d=dt: self.edit.setDateTime(QDateTime(d)))
            quick.addWidget(b)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(tr("ok"))
        buttons.button(QDialogButtonBox.Cancel).setText(tr("cancel"))
        clear = buttons.addButton(tr("clear"), QDialogButtonBox.ResetRole)
        clear.clicked.connect(self._clear)
        buttons.accepted.connect(self._ok)
        buttons.rejected.connect(self.reject)

        lay = QVBoxLayout(self)
        lay.addWidget(self.edit)
        lay.addLayout(quick)
        lay.addWidget(buttons)

    def _ok(self):
        self.result_due = self.edit.dateTime().toPython().replace(second=0, microsecond=0)
        self.accept()

    def _clear(self):
        self.result_due = None
        self.cleared = True
        self.accept()


class StickyWindow(QWidget):
    def __init__(self, store: Store, entry_script: Optional[Path] = None):
        super().__init__(None)
        self.store = store
        self.entry_script = entry_script
        self._drag_offset: Optional[QPoint] = None
        self._populating = False
        i18n.set_language(i18n.resolve(store.settings.get("language"), system_language()))

        self.setWindowTitle(tr("app_title"))
        self.setWindowIcon(make_icon())
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumSize(300, 260)
        self._apply_flags(show=False)

        self._build()
        self._build_tray()
        self.apply_theme()
        self.setWindowOpacity(float(self.store.settings.get("opacity", 0.95)))
        self._restore_geometry()
        self.refresh_tags()
        self.refresh_tasks()

        self._save_geom_timer = QTimer(self, singleShot=True, interval=600)
        self._save_geom_timer.timeout.connect(self._save_geometry)

        self.reminder_timer = QTimer(self, interval=20_000)
        self.reminder_timer.timeout.connect(self.check_reminders)
        self.reminder_timer.start()
        QTimer.singleShot(1500, self.check_reminders)

    # ---------------- layout ----------------
    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.root = QWidget(objectName="Root")
        outer.addWidget(self.root)
        lay = QVBoxLayout(self.root)
        lay.setContentsMargins(8, 4, 8, 4)
        lay.setSpacing(6)

        # title bar
        self.titlebar = QWidget(objectName="TitleBar")
        tb = QHBoxLayout(self.titlebar)
        tb.setContentsMargins(0, 0, 0, 0)
        tb.setSpacing(2)
        self.sidebar_btn = QToolButton(text="☰")
        self.sidebar_btn.clicked.connect(self.toggle_sidebar)
        self.title = QLabel("To-Do", objectName="Title")
        self.pin_btn = QToolButton(text="📌", checkable=True)
        self.pin_btn.setChecked(bool(self.store.settings["always_on_top"]))
        self.pin_btn.toggled.connect(self.set_always_on_top)
        self.menu_btn = QToolButton(text="⚙")
        self.menu_btn.setPopupMode(QToolButton.InstantPopup)
        self.menu_btn.setMenu(self._build_settings_menu())
        self.min_btn = QToolButton(text="—")
        self.min_btn.clicked.connect(self.minimize)
        self.close_btn = QToolButton(text="✕")
        self.close_btn.clicked.connect(self.quit_app)
        for w in (self.sidebar_btn, self.title):
            tb.addWidget(w)
        tb.addStretch(1)
        for w in (self.pin_btn, self.menu_btn, self.min_btn, self.close_btn):
            tb.addWidget(w)
        lay.addWidget(self.titlebar)

        body = QHBoxLayout()
        body.setSpacing(8)
        lay.addLayout(body, 1)

        # sidebar
        self.sidebar = QFrame(objectName="Sidebar")
        self.sidebar.setFixedWidth(104)
        sl = QVBoxLayout(self.sidebar)
        sl.setContentsMargins(4, 6, 4, 6)
        sl.setSpacing(4)
        self.tag_list = QListWidget(objectName="Tags")
        self.tag_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tag_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tag_list.customContextMenuRequested.connect(self._tag_menu)
        self.tag_list.currentItemChanged.connect(self._tag_selected)
        self.tag_list.itemDoubleClicked.connect(lambda it: self.rename_tag(it.data(ROLE_ID)))
        self.add_tag_btn = QToolButton()
        self.add_tag_btn.clicked.connect(self.add_tag_dialog)
        sl.addWidget(self.tag_list, 1)
        sl.addWidget(self.add_tag_btn)
        body.addWidget(self.sidebar)
        self.sidebar.setVisible(bool(self.store.settings.get("sidebar_visible", True)))

        # main column
        main = QVBoxLayout()
        main.setSpacing(6)
        self.input = QLineEdit()
        self.input.returnPressed.connect(self.add_task_from_input)
        main.addWidget(self.input)

        self.task_list = QListWidget(objectName="Tasks")
        self.task_list.setItemDelegate(TaskDelegate(self))
        self.task_list.setDragDropMode(QAbstractItemView.InternalMove)
        self.task_list.setDefaultDropAction(Qt.MoveAction)
        self.task_list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.task_list.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
        self.task_list.setWordWrap(True)
        self.task_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.task_list.setTextElideMode(Qt.ElideRight)
        self.task_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.task_list.customContextMenuRequested.connect(self._task_menu)
        self.task_list.itemChanged.connect(self._task_item_changed)
        self.task_list.model().rowsMoved.connect(self._rows_moved)
        main.addWidget(self.task_list, 1)

        bottom = QHBoxLayout()
        self.count_label = QLabel(objectName="Muted")
        self.clear_btn = QToolButton()
        self.clear_btn.clicked.connect(self.clear_done)
        bottom.addWidget(self.count_label)
        bottom.addStretch(1)
        bottom.addWidget(self.clear_btn)
        bottom.addWidget(QSizeGrip(self), 0, Qt.AlignBottom | Qt.AlignRight)
        main.addLayout(bottom)
        body.addLayout(main, 1)

        self.del_act = QAction(self.task_list)
        self.del_act.setShortcut(QKeySequence.Delete)
        self.del_act.setShortcutContext(Qt.WidgetShortcut)  # not while editing a task's text
        self.del_act.triggered.connect(self.delete_selected)
        self.task_list.addAction(self.del_act)
        self._apply_static_texts()

    def _apply_static_texts(self) -> None:
        self.setWindowTitle(tr("app_title"))
        self.sidebar_btn.setToolTip(tr("tip_sidebar"))
        self.pin_btn.setToolTip(tr("tip_pin"))
        self.menu_btn.setToolTip(tr("tip_settings"))
        self.min_btn.setToolTip(tr("tip_minimize"))
        self.close_btn.setToolTip(tr("tip_quit"))
        self.add_tag_btn.setText(tr("add_tag_button"))
        self.add_tag_btn.setToolTip(tr("new_tag"))
        self.input.setPlaceholderText(tr("input_placeholder"))
        self.clear_btn.setText(tr("clear_done"))
        self.del_act.setText(tr("delete"))

    def set_language(self, setting: Optional[str]) -> None:
        """setting: None follows Windows, or 'zh' / 'en'. Takes effect immediately."""
        self.store.set_setting("language", setting)
        i18n.set_language(i18n.resolve(setting, system_language()))
        self._apply_static_texts()
        old = self.menu_btn.menu()
        self.menu_btn.setMenu(self._build_settings_menu())
        if old:
            old.deleteLater()
        self._build_tray_menu()
        self._refresh_all()

    def _build_settings_menu(self) -> QMenu:
        menu = QMenu(self)
        theme_menu = menu.addMenu(tr("theme"))
        self.theme_group = QActionGroup(self)
        for key in THEMES:
            a = theme_menu.addAction(tr(f"theme_{key}"))
            a.setCheckable(True)
            a.setChecked(key == self.store.settings["theme"])
            a.triggered.connect(lambda _=False, k=key: self.set_theme(k))
            self.theme_group.addAction(a)

        op_menu = menu.addMenu(tr("opacity"))
        self.op_group = QActionGroup(self)
        cur = float(self.store.settings.get("opacity", 0.95))
        for v in OPACITIES:
            a = op_menu.addAction(f"{int(v * 100)}%")
            a.setCheckable(True)
            a.setChecked(abs(v - cur) < 0.01)
            a.triggered.connect(lambda _=False, x=v: self.set_opacity(x))
            self.op_group.addAction(a)

        menu.addSeparator()
        self.hide_done_act = menu.addAction(tr("hide_done"))
        self.hide_done_act.setCheckable(True)
        self.hide_done_act.setChecked(bool(self.store.settings.get("hide_done")))
        self.hide_done_act.toggled.connect(self.set_hide_done)

        self.autostart_act = menu.addAction(tr("autostart"))
        self.autostart_act.setCheckable(True)
        if autostart.is_supported() and self.entry_script:
            self.autostart_act.setChecked(autostart.is_enabled())
            self.autostart_act.toggled.connect(self.set_autostart)
        else:
            self.autostart_act.setEnabled(False)
            self.autostart_act.setToolTip(tr("autostart_only_win"))

        lang_menu = menu.addMenu(tr("language"))
        self.lang_group = QActionGroup(self)
        cur_lang = self.store.settings.get("language")
        for setting, label in ((None, tr("lang_system")), ("zh", "中文"), ("en", "English")):
            a = lang_menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(cur_lang == setting)
            a.triggered.connect(lambda _=False, s=setting: self.set_language(s))
            self.lang_group.addAction(a)

        menu.addSeparator()
        menu.addAction(tr("open_data_dir")).triggered.connect(self.open_data_dir)
        menu.addAction(tr("quit")).triggered.connect(self.quit_app)
        return menu

    def _build_tray(self) -> None:
        self.tray: Optional[QSystemTrayIcon] = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(make_icon(), self)
        self._build_tray_menu()
        self.tray.activated.connect(
            lambda reason: self.toggle_visible() if reason == QSystemTrayIcon.Trigger else None)
        self.tray.messageClicked.connect(self.show_and_raise)
        self.tray.show()

    def _build_tray_menu(self) -> None:
        if not self.tray:
            return
        self.tray.setToolTip(tr("app_title"))
        m = QMenu()
        m.addAction(tr("tray_toggle")).triggered.connect(self.toggle_visible)
        m.addAction(tr("quit")).triggered.connect(self.quit_app)
        self._tray_menu = m  # keep a reference; the tray does not own it
        self.tray.setContextMenu(m)

    # ---------------- window behaviour ----------------
    def _apply_flags(self, show: bool = True) -> None:
        flags = Qt.Window | Qt.FramelessWindowHint
        if self.store.settings.get("always_on_top"):
            flags |= Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        if show:
            self.show()

    def set_always_on_top(self, on: bool) -> None:
        self.store.set_setting("always_on_top", bool(on))
        geom = self.geometry()
        self._apply_flags(show=True)
        self.setGeometry(geom)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.titlebar.geometry().contains(self.root.mapFrom(self, e.position().toPoint())):
            self._drag_offset = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._drag_offset is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag_offset)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        self._drag_offset = None
        super().mouseReleaseEvent(e)

    def moveEvent(self, e):
        super().moveEvent(e)
        if hasattr(self, "_save_geom_timer"):
            self._save_geom_timer.start()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if hasattr(self, "_save_geom_timer"):
            self._save_geom_timer.start()

    def _save_geometry(self) -> None:
        g = self.geometry()
        self.store.set_setting("geometry", [g.x(), g.y(), g.width(), g.height()])

    def _restore_geometry(self) -> None:
        g = self.store.settings.get("geometry")
        screen = QApplication.primaryScreen()
        avail = screen.availableGeometry() if screen else QRect(0, 0, 1280, 800)
        if g and len(g) == 4:
            rect = QRect(*g)
            on_screen = any(s.availableGeometry().intersects(rect) for s in QApplication.screens())
            if on_screen:
                self.setGeometry(rect)
                return
        w, h = 380, 460
        self.setGeometry(avail.right() - w - 30, avail.top() + 60, w, h)

    def minimize(self) -> None:
        if self.tray:
            self.hide()
        else:
            self.showMinimized()

    def toggle_visible(self) -> None:
        if self.isVisible() and not self.isMinimized():
            self.hide()
        else:
            self.show_and_raise()

    def show_and_raise(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def quit_app(self) -> None:
        self._save_geometry()
        if self.tray:
            self.tray.hide()
        QApplication.quit()

    def toggle_sidebar(self) -> None:
        vis = not self.sidebar.isVisible()
        self.sidebar.setVisible(vis)
        self.store.set_setting("sidebar_visible", vis)

    # ---------------- settings ----------------
    def apply_theme(self) -> None:
        self.setStyleSheet(stylesheet(self.store.settings["theme"]))
        self.task_list.viewport().update()

    def set_theme(self, key: str) -> None:
        self.store.set_setting("theme", key)
        self.apply_theme()
        self.refresh_tasks()

    def set_opacity(self, value: float) -> None:
        self.store.set_setting("opacity", value)
        self.setWindowOpacity(value)

    def set_hide_done(self, on: bool) -> None:
        self.store.set_setting("hide_done", bool(on))
        self.refresh_tasks()

    def set_autostart(self, on: bool) -> None:
        try:
            autostart.set_enabled(on, self.entry_script)
        except Exception as exc:  # registry errors
            QMessageBox.warning(self, tr("autostart"), tr("autostart_failed", error=exc))
            self.autostart_act.blockSignals(True)
            self.autostart_act.setChecked(not on)
            self.autostart_act.blockSignals(False)

    def open_data_dir(self) -> None:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        self.store.path.parent.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.store.path.parent)))

    # ---------------- tags ----------------
    @property
    def current_tag(self) -> str:
        return self.store.settings.get("selected_tag", ALL_TAG)

    def refresh_tags(self) -> None:
        self._populating = True
        self.tag_list.clear()
        entries = [(ALL_TAG, tr("all"), None)] + [(t["id"], t["name"], t["color"]) for t in self.store.tags]
        selected_row = 0
        for row, (tid, name, color) in enumerate(entries):
            n = self.store.task_count(tid)
            it = QListWidgetItem(f"{name}  {n}" if n else name)
            it.setData(ROLE_ID, tid)
            if color:
                pm = QPixmap(10, 10)
                pm.fill(Qt.transparent)
                p = QPainter(pm)
                p.setRenderHint(QPainter.Antialiasing)
                p.setBrush(QColor(color))
                p.setPen(Qt.NoPen)
                p.drawEllipse(1, 1, 8, 8)
                p.end()
                it.setIcon(QIcon(pm))
            self.tag_list.addItem(it)
            if tid == self.current_tag:
                selected_row = row
        self.tag_list.setCurrentRow(selected_row)
        self._populating = False
        tag = self.store.tag(self.current_tag)
        self.title.setText(tr("title_with_tag", name=tag["name"] if tag else tr("all")))

    def _tag_selected(self, cur: QListWidgetItem, _prev) -> None:
        if self._populating or cur is None:
            return
        self.store.set_setting("selected_tag", cur.data(ROLE_ID))
        self.refresh_tags()
        self.refresh_tasks()

    def add_tag_dialog(self) -> None:
        name, ok = self._ask_text(tr("new_tag"), tr("tag_name"))
        if ok and name.strip():
            tag = self.store.add_tag(name)
            self.store.set_setting("selected_tag", tag["id"])
            self.refresh_tags()
            self.refresh_tasks()

    def rename_tag(self, tag_id: str) -> None:
        tag = self.store.tag(tag_id)
        if not tag:
            return
        name, ok = self._ask_text(tr("rename_tag"), tr("tag_name"), tag["name"])
        if ok and name.strip():
            self.store.rename_tag(tag_id, name)
            self.refresh_tags()

    def _ask_text(self, title: str, label: str, text: str = "") -> tuple[str, bool]:
        dlg = QInputDialog(self)
        dlg.setWindowTitle(title)
        dlg.setLabelText(label)
        dlg.setTextValue(text)
        dlg.setOkButtonText(tr("ok"))
        dlg.setCancelButtonText(tr("cancel"))
        ok = dlg.exec() == QDialog.Accepted
        return dlg.textValue(), ok

    def _confirm(self, title: str, text: str) -> bool:
        box = QMessageBox(QMessageBox.Question, title, text, parent=self)
        yes = box.addButton(tr("yes"), QMessageBox.YesRole)
        box.addButton(tr("no"), QMessageBox.NoRole)
        box.exec()
        return box.clickedButton() is yes

    def _tag_menu(self, pos) -> None:
        it = self.tag_list.itemAt(pos)
        menu = QMenu(self)
        menu.addAction(tr("new_tag")).triggered.connect(self.add_tag_dialog)
        if it and it.data(ROLE_ID) != ALL_TAG:
            tid = it.data(ROLE_ID)
            menu.addAction(tr("rename")).triggered.connect(lambda: self.rename_tag(tid))
            menu.addAction(tr("change_color")).triggered.connect(lambda: self._change_tag_color(tid))
            menu.addSeparator()
            menu.addAction(tr("delete_tag")).triggered.connect(lambda: self._delete_tag(tid))
        menu.exec(self.tag_list.mapToGlobal(pos))

    def _change_tag_color(self, tid: str) -> None:
        tag = self.store.tag(tid)
        c = QColorDialog.getColor(QColor(tag["color"]), self, tr("tag_color"))
        if c.isValid():
            self.store.set_tag_color(tid, c.name())
            self.refresh_tags()
            self.refresh_tasks()

    def _delete_tag(self, tid: str) -> None:
        tag = self.store.tag(tid)
        if self._confirm(tr("delete_tag"), tr("delete_tag_confirm", name=tag["name"])):
            self.store.delete_tag(tid)
            self.refresh_tags()
            self.refresh_tasks()

    # ---------------- tasks ----------------
    def refresh_tasks(self) -> None:
        self._populating = True
        self.task_list.clear()
        now = datetime.now()
        c = colors(self.store.settings["theme"])
        show_tag_color = self.current_tag == ALL_TAG
        hide_done = bool(self.store.settings.get("hide_done"))
        visible = list(self.store.visible_tasks(self.current_tag, hide_done=hide_done))
        for t in visible:
            it = QListWidgetItem(t["text"])
            it.setData(ROLE_ID, t["id"])
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable
                        | Qt.ItemIsEditable | Qt.ItemIsDragEnabled)
            it.setCheckState(Qt.Checked if t["done"] else Qt.Unchecked)
            due = self.store.due_of(t)
            if due:
                it.setData(ROLE_DUE, fmt_due(due, now))
                it.setData(ROLE_OVERDUE, (not t["done"]) and due <= now)
                it.setToolTip(t["text"] + "\n" + tr("due_tooltip", due=f"{due:%Y-%m-%d %H:%M}"))
            else:
                it.setToolTip(t["text"])
            tag = self.store.tag(t.get("tag_id"))
            if show_tag_color and tag:
                it.setData(ROLE_TAGCOLOR, tag["color"])
            if t["done"]:
                f = it.font()
                f.setStrikeOut(True)
                it.setFont(f)
                it.setForeground(QColor(c["muted"]))
            self.task_list.addItem(it)
        open_count = sum(1 for t in visible if not t["done"])
        self.count_label.setText(tr("open_count", n=open_count) if visible else tr("no_tasks"))
        self._populating = False

    def _refresh_all(self) -> None:
        self.refresh_tasks()
        self.refresh_tags()

    def add_task_from_input(self) -> None:
        text = self.input.text().strip()
        if not text:
            return
        self.store.add_task(text, self.current_tag)
        self.input.clear()
        self._refresh_all()
        self.task_list.scrollToBottom()

    def _task_item_changed(self, it: QListWidgetItem) -> None:
        if self._populating:
            return
        tid = it.data(ROLE_ID)
        task = self.store.task(tid)
        if not task:
            return
        done = it.checkState() == Qt.Checked
        text = it.text().strip()
        if done != task["done"]:
            self.store.set_done(tid, done)
        if text and text != task["text"]:
            self.store.update_text(tid, text)
        # Defer the rebuild: we are inside a signal from the list itself.
        QTimer.singleShot(0, self._refresh_all)

    def _rows_moved(self, *_args) -> None:
        if self._populating:
            return
        ids = [self.task_list.item(i).data(ROLE_ID) for i in range(self.task_list.count())]
        self.store.reorder_visible(ids)

    def _task_menu(self, pos) -> None:
        it = self.task_list.itemAt(pos)
        if not it:
            return
        tid = it.data(ROLE_ID)
        task = self.store.task(tid)
        menu = QMenu(self)
        menu.addAction(tr("edit")).triggered.connect(lambda: self.task_list.editItem(it))
        menu.addAction(tr("set_due")).triggered.connect(lambda: self.edit_due(tid))
        move = menu.addMenu(tr("move_to_tag"))
        none_act = move.addAction(tr("no_tag"))
        none_act.triggered.connect(lambda: self._move_task(tid, None))
        for tag in self.store.tags:
            a = move.addAction(tag["name"])
            a.setCheckable(True)
            a.setChecked(task.get("tag_id") == tag["id"])
            a.triggered.connect(lambda _=False, t=tag["id"]: self._move_task(tid, t))
        menu.addSeparator()
        menu.addAction(tr("delete")).triggered.connect(lambda: self._delete_task(tid))
        menu.exec(self.task_list.mapToGlobal(pos))

    def _move_task(self, tid: str, tag_id: Optional[str]) -> None:
        self.store.set_tag(tid, tag_id)
        self._refresh_all()

    def edit_due(self, tid: str) -> None:
        task = self.store.task(tid)
        dlg = DueDialog(self, self.store.due_of(task))
        dlg.setStyleSheet(self.styleSheet())
        if dlg.exec() == QDialog.Accepted:
            self.store.set_due(tid, dlg.result_due)
            self.refresh_tasks()

    def _delete_task(self, tid: str) -> None:
        self.store.delete_task(tid)
        self._refresh_all()

    def delete_selected(self) -> None:
        it = self.task_list.currentItem()
        if it:
            self._delete_task(it.data(ROLE_ID))

    def clear_done(self) -> None:
        if self.store.clear_done(self.current_tag):
            self._refresh_all()

    # ---------------- reminders ----------------
    def check_reminders(self, now: Optional[datetime] = None) -> list[dict]:
        hits = self.store.pop_due_reminders(now)
        for t in hits:
            if self.tray:
                self.tray.showMessage(tr("task_due"), t["text"], make_icon(), 10_000)
            QApplication.alert(self, 0)
        # Repaint overdue colors / "今天" labels even without new hits.
        if self.task_list.state() != QAbstractItemView.EditingState:
            self.refresh_tasks()
        return hits
