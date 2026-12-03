"""To-Do 便签 entry point.

Run with:  pythonw main.pyw   (no console window)
      or:  python main.pyw    (shows errors in the console)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtCore import QLockFile
from PySide6.QtWidgets import QApplication, QMessageBox

from todo_sticky.store import Store, default_data_dir
from todo_sticky.ui import StickyWindow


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

    data_dir = default_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(data_dir / "instance.lock"))
    if not lock.tryLock(100):
        QMessageBox.information(None, "To-Do 便签", "便签已经在运行了（看看系统托盘）。")
        return 0

    window = StickyWindow(Store(), entry_script=Path(__file__).resolve())
    window.show()
    code = app.exec()
    lock.unlock()
    return code


if __name__ == "__main__":
    sys.exit(main())
