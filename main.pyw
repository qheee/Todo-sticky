"""To-Do 便签 entry point.

Run with:  pythonw main.pyw   (no console window)
      or:  python main.pyw    (shows errors in the console)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtCore import QLockFile
from PySide6.QtWidgets import QApplication, QMessageBox

from todo_sticky import i18n
from todo_sticky.i18n import tr
from todo_sticky.store import Store, default_data_dir
from todo_sticky.ui import StickyWindow, system_language


def main() -> int:
    if sys.platform == "win32":
        # Own taskbar identity, so Windows shows our icon instead of Python's.
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("TodoSticky.App")
        except Exception:
            pass

    app = QApplication(sys.argv)
    app.setApplicationName("TodoSticky")

    # Before the store is loaded, use the Windows language (first-launch tag names, warnings).
    i18n.set_language(system_language())

    data_dir = default_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(data_dir / "instance.lock"))
    if not lock.tryLock(100):
        QMessageBox.information(None, tr("app_title"), tr("already_running"))
        return 0

    store = Store(default_tag_names=(tr("default_tag_1"), tr("default_tag_2")))
    window = StickyWindow(store, entry_script=Path(__file__).resolve())
    window.show()
    code = app.exec()
    lock.unlock()
    return code


if __name__ == "__main__":
    sys.exit(main())
