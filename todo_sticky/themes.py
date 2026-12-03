"""Color themes and the stylesheet built from them."""

THEMES = {
    "yellow": {"name": "便签黄", "bg": "#fff7b1", "side": "#fbe98a", "text": "#3b3a30", "muted": "#8a856a",
               "accent": "#c9a400", "input": "#fffbe0", "border": "#e6d36a", "hover": "#f6ea9c", "sel": "#f0dc6e"},
    "mint":   {"name": "薄荷绿", "bg": "#dff5e6", "side": "#c6ebd2", "text": "#24382c", "muted": "#6f8a78",
               "accent": "#2e9d5b", "input": "#f0fbf3", "border": "#a9dbb9", "hover": "#cfeeda", "sel": "#b5e3c4"},
    "pink":   {"name": "樱花粉", "bg": "#fde4ec", "side": "#f9cddb", "text": "#43282f", "muted": "#9a7680",
               "accent": "#d8487a", "input": "#fff2f6", "border": "#f0b3c6", "hover": "#fad6e2", "sel": "#f5bfd1"},
    "blue":   {"name": "天空蓝", "bg": "#e1effc", "side": "#c9e1f8", "text": "#22313f", "muted": "#6e8396",
               "accent": "#2f7fd1", "input": "#f1f8fe", "border": "#a9cbed", "hover": "#d3e7fa", "sel": "#b8d7f5"},
    "dark":   {"name": "夜间", "bg": "#262a30", "side": "#1e2126", "text": "#e6e6e6", "muted": "#8b9097",
               "accent": "#e0b84f", "input": "#30353c", "border": "#3b4048", "hover": "#30353c", "sel": "#3a4049"},
}

from pathlib import Path

CHECK_ICON = (Path(__file__).resolve().parent / "check.svg").as_posix()

FONT ='"Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", "PingFang SC", sans-serif'


def stylesheet(key: str) -> str:
    c = THEMES.get(key, THEMES["yellow"])
    return f"""
    QWidget#Root {{ background: {c['bg']}; border: 1px solid {c['border']}; border-radius: 8px; }}
    QWidget {{ color: {c['text']}; font-family: {FONT}; font-size: 13px; }}
    QWidget#TitleBar {{ background: transparent; }}
    QLabel#Title {{ font-weight: 600; font-size: 13px; }}
    QLabel#Muted {{ color: {c['muted']}; font-size: 12px; }}
    QToolButton {{ background: transparent; border: none; border-radius: 4px; padding: 2px 6px; color: {c['muted']}; }}
    QToolButton:hover {{ background: {c['hover']}; color: {c['text']}; }}
    QToolButton:checked {{ color: {c['accent']}; background: {c['sel']}; }}
    QToolButton::menu-indicator {{ image: none; width: 0; }}
    QFrame#Sidebar {{ background: {c['side']}; border-radius: 6px; }}
    QListWidget {{ background: transparent; border: none; outline: none; }}
    QListWidget::item {{ padding: 5px 4px; border-radius: 4px; }}
    QListWidget::item:hover {{ background: {c['hover']}; }}
    QListWidget::item:selected {{ background: {c['sel']}; color: {c['text']}; }}
    QListWidget#Tasks::item {{ border-bottom: 1px solid {c['border']}; border-radius: 0; }}
    QListWidget#Tasks::indicator {{ width: 14px; height: 14px; border: 1.5px solid {c['muted']};
        border-radius: 4px; background: {c['input']}; }}
    QListWidget#Tasks::indicator:hover {{ border: 1.5px solid {c['accent']}; }}
    QListWidget#Tasks::indicator:checked {{ background: {c['accent']}; border: 1.5px solid {c['accent']};
        image: url({CHECK_ICON}); }}
    QLineEdit {{ background: {c['input']}; border: 1px solid {c['border']}; border-radius: 5px; padding: 5px 7px; }}
    QLineEdit:focus {{ border: 1px solid {c['accent']}; }}
    QPushButton {{ background: {c['input']}; border: 1px solid {c['border']}; border-radius: 5px; padding: 4px 10px; }}
    QPushButton:hover {{ border: 1px solid {c['accent']}; }}
    QMenu {{ background: {c['input']}; border: 1px solid {c['border']}; padding: 4px; }}
    QMenu::item {{ padding: 5px 22px 5px 22px; border-radius: 4px; }}
    QMenu::item:selected {{ background: {c['sel']}; }}
    QMenu::separator {{ height: 1px; background: {c['border']}; margin: 4px 6px; }}
    QScrollBar:vertical {{ background: transparent; width: 6px; }}
    QScrollBar::handle:vertical {{ background: {c['border']}; border-radius: 3px; min-height: 24px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
    QDialog {{ background: {c['bg']}; }}
    QDateTimeEdit {{ background: {c['input']}; border: 1px solid {c['border']}; border-radius: 5px; padding: 4px; }}
    """


def colors(key: str) -> dict:
    return THEMES.get(key, THEMES["yellow"])
