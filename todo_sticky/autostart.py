"""Start with Windows, through the per-user Run registry key (no admin rights needed)."""
from __future__ import annotations

import sys
from pathlib import Path

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "TodoSticky"


def is_supported() -> bool:
    return sys.platform == "win32"


def pythonw_path(executable: str = sys.executable) -> str:
    """Prefer pythonw.exe so no console window appears at login."""
    exe = Path(executable)
    candidate = exe.with_name("pythonw.exe")
    if exe.name.lower() == "python.exe" and candidate.exists():
        return str(candidate)
    return str(exe)


def build_command(script: Path, executable: str = sys.executable) -> str:
    return f'"{pythonw_path(executable)}" "{Path(script).resolve()}"'


def is_enabled() -> bool:
    if not is_supported():
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, VALUE_NAME)
            return True
    except OSError:
        return False


def set_enabled(enabled: bool, script: Path) -> None:
    if not is_supported():
        raise RuntimeError("开机自启只支持 Windows")
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, build_command(script))
        else:
            try:
                winreg.DeleteValue(key, VALUE_NAME)
            except FileNotFoundError:
                pass
