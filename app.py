# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
import sys

from PyQt5.QtWidgets import QApplication

from core import __version__
from core.main_window import MainWindow
from core.ui.icons import app_icon
from core.ui.theme import ThemeManager

APP_NAME = "Smart 2FA Manager"
ORGANIZATION = "smart-2fa-manager"
DEFAULT_THEME = "system"


def main() -> int:
    application = QApplication(sys.argv)
    application.setApplicationName(APP_NAME)
    application.setApplicationDisplayName(APP_NAME)
    application.setOrganizationName(ORGANIZATION)
    application.setApplicationVersion(__version__)
    application.setStyle("Fusion")
    application.setWindowIcon(app_icon())

    ThemeManager.apply(application, DEFAULT_THEME)

    window = MainWindow()
    window.show()

    if DEFAULT_THEME == "system":
        ThemeManager.watch_system(application, window.apply_theme)

    return application.exec_()


if __name__ == "__main__":
    sys.exit(main())
