"""Interface strings in Chinese and English. User content (tasks, tag names) is never translated."""
from __future__ import annotations

from typing import Iterable, Optional

LANGUAGES = ("zh", "en")

STRINGS: dict[str, dict[str, str]] = {
    # window and title bar
    "app_title":          {"zh": "To-Do 便签", "en": "To-Do Sticky"},
    "title_with_tag":     {"zh": "To-Do · {name}", "en": "To-Do · {name}"},
    "tip_sidebar":        {"zh": "显示/隐藏标签栏", "en": "Show/hide tags"},
    "tip_pin":            {"zh": "始终置顶", "en": "Always on top"},
    "tip_settings":       {"zh": "设置", "en": "Settings"},
    "tip_minimize":       {"zh": "最小化到托盘", "en": "Minimize to tray"},
    "tip_quit":           {"zh": "退出", "en": "Quit"},
    # sidebar
    "all":                {"zh": "全部", "en": "All"},
    "add_tag_button":     {"zh": "＋ 标签", "en": "＋ Tag"},
    "new_tag":            {"zh": "新建标签", "en": "New tag"},
    "tag_name":           {"zh": "标签名称：", "en": "Tag name:"},
    "rename_tag":         {"zh": "重命名标签", "en": "Rename tag"},
    "rename":             {"zh": "重命名", "en": "Rename"},
    "change_color":       {"zh": "更改颜色", "en": "Change color"},
    "tag_color":          {"zh": "标签颜色", "en": "Tag color"},
    "delete_tag":         {"zh": "删除标签", "en": "Delete tag"},
    "delete_tag_confirm": {"zh": "删除标签「{name}」？\n其中的任务会保留在「全部」里。",
                           "en": "Delete tag \"{name}\"?\nIts tasks will stay under \"All\"."},
    "default_tag_1":      {"zh": "工作", "en": "Work"},
    "default_tag_2":      {"zh": "生活", "en": "Life"},
    # tasks
    "input_placeholder":  {"zh": "添加任务，回车确认", "en": "Add a task, press Enter"},
    "clear_done":         {"zh": "清除已完成", "en": "Clear done"},
    "open_count":         {"zh": "{n} 项未完成", "en": "{n} open"},
    "no_tasks":           {"zh": "暂无任务", "en": "No tasks"},
    "edit":               {"zh": "编辑", "en": "Edit"},
    "set_due":            {"zh": "设置截止时间…", "en": "Set due time…"},
    "move_to_tag":        {"zh": "移动到标签", "en": "Move to tag"},
    "no_tag":             {"zh": "无标签", "en": "No tag"},
    "delete":             {"zh": "删除", "en": "Delete"},
    "due_tooltip":        {"zh": "截止：{due}", "en": "Due: {due}"},
    "today":              {"zh": "今天 {time}", "en": "Today {time}"},
    "tomorrow":           {"zh": "明天 {time}", "en": "Tomorrow {time}"},
    # due dialog
    "due_title":          {"zh": "截止时间", "en": "Due time"},
    "in_1_hour":          {"zh": "1 小时后", "en": "In 1 hour"},
    "tonight":            {"zh": "今晚 20:00", "en": "Tonight 20:00"},
    "tomorrow_morning":   {"zh": "明早 9:00", "en": "Tomorrow 9:00"},
    "ok":                 {"zh": "确定", "en": "OK"},
    "cancel":             {"zh": "取消", "en": "Cancel"},
    "clear":              {"zh": "清除", "en": "Clear"},
    "yes":                {"zh": "是", "en": "Yes"},
    "no":                 {"zh": "否", "en": "No"},
    # settings menu
    "theme":              {"zh": "主题颜色", "en": "Theme"},
    "opacity":            {"zh": "透明度", "en": "Opacity"},
    "hide_done":          {"zh": "隐藏已完成", "en": "Hide done"},
    "autostart":          {"zh": "开机自启", "en": "Start with Windows"},
    "autostart_only_win": {"zh": "仅 Windows 可用", "en": "Windows only"},
    "autostart_failed":   {"zh": "设置失败：{error}", "en": "Failed: {error}"},
    "language":           {"zh": "语言 / Language", "en": "Language / 语言"},
    "lang_system":        {"zh": "跟随系统", "en": "Follow system"},
    "open_data_dir":      {"zh": "打开数据文件夹", "en": "Open data folder"},
    "quit":               {"zh": "退出", "en": "Quit"},
    # themes
    "theme_yellow":       {"zh": "便签黄", "en": "Yellow"},
    "theme_mint":         {"zh": "薄荷绿", "en": "Mint"},
    "theme_pink":         {"zh": "樱花粉", "en": "Pink"},
    "theme_blue":         {"zh": "天空蓝", "en": "Sky blue"},
    "theme_dark":         {"zh": "夜间", "en": "Dark"},
    # tray, reminders, startup
    "tray_toggle":        {"zh": "显示 / 隐藏", "en": "Show / hide"},
    "task_due":           {"zh": "任务到期", "en": "Task due"},
    "already_running":    {"zh": "便签已经在运行了（看看系统托盘）。",
                           "en": "The sticky note is already running (check the system tray)."},
}

_current = "zh"


def language_from_locales(ui_languages: Iterable[str]) -> str:
    """Pick 'zh' if the first preferred UI language is Chinese, otherwise 'en'."""
    for name in ui_languages:
        return "zh" if name.lower().replace("_", "-").startswith("zh") else "en"
    return "en"


def resolve(setting: Optional[str], system_language: str) -> str:
    """setting is None (follow system), 'zh' or 'en'."""
    return setting if setting in LANGUAGES else system_language


def set_language(lang: str) -> None:
    global _current
    _current = lang if lang in LANGUAGES else "en"


def current() -> str:
    return _current


def tr(key: str, **kwargs) -> str:
    text = STRINGS[key][_current]
    return text.format(**kwargs) if kwargs else text
