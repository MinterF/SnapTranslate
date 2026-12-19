import ctypes
import os
import sys

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QIcon
from PyQt5.QtWidgets import QApplication, QDialog

from app.config import ConfigManager
from app.constants import ICON_PATH
from app.database import DatabaseManager
from app.ui.login_dialog import LoginDialog
from app.ui.main_window import MainWindow
from app.ui.themes import get_theme_stylesheet


def _set_windows_taskbar_app_id() -> None:
    """Регистрирует AppUserModelID для отображения собственной иконки на панели задач Windows."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "ScreenTranslator.VKR.2.1"
            )
        except Exception:
            pass


def main() -> int:
    _set_windows_taskbar_app_id()
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    if os.path.exists(ICON_PATH):
        app.setWindowIcon(QIcon(ICON_PATH))

    config_manager = ConfigManager()
    db = DatabaseManager()

    exit_code = 0
    try:
        while True:
            login_dlg = LoginDialog(db)
            login_dlg.setStyleSheet(get_theme_stylesheet(config_manager.get("theme", "dark")))
            if login_dlg.exec_() != QDialog.Accepted or login_dlg.authenticated_user is None:
                break

            window = MainWindow(db, config_manager, login_dlg.authenticated_user)
            window.show()
            exit_code = app.exec_()

            if not window.switch_user_requested:
                break
    finally:
        db.close()

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
