# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QApplication,
    QDialog,
    QGridLayout,
    QLabel,
    QProgressBar,
    QVBoxLayout,
)

from core.managers.totp_manager import TOTP_PERIOD
from core.ui.theme import ModernStyle, ThemeManager
from core.ui.widgets import make_button


class GetCodeDialog(QDialog):

    def __init__(self, parent=None, service: str = "", code: str = "",
                 remaining: int = TOTP_PERIOD) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"TOTP Code - {service}")
        self.setMinimumWidth(380)
        self._code = code

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        layout.addWidget(QLabel(service))

        self.code_label = QLabel(code)
        self.code_label.setAlignment(Qt.AlignCenter)
        self.code_label.setStyleSheet(
            f"QLabel {{ color: {ThemeManager.colors()['accent_green']};"
            f" font-family: {ModernStyle.MONOSPACE_FAMILY};"
            f" font-size: 34px; font-weight: bold; letter-spacing: 6px;"
            f" background-color: {ThemeManager.colors()['bg_medium']};"
            f" border: 1px solid {ThemeManager.colors()['border']};"
            f" border-radius: 6px; padding: 14px; }}"
        )
        layout.addWidget(self.code_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, TOTP_PERIOD)
        self.progress.setValue(remaining)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet(ThemeManager.progress_style(
            ThemeManager.colors()["selection"]
        ))
        layout.addWidget(self.progress)

        self.remaining_label = QLabel("")
        self.remaining_label.setObjectName("muted")
        self.remaining_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.remaining_label)

        buttons = QGridLayout()
        buttons.setSpacing(8)
        copy_button = make_button("Copy", "success", self, 110)
        copy_button.clicked.connect(self.copy_code)
        close_button = make_button("Close", "primary", self, 110)
        close_button.setDefault(True)
        close_button.clicked.connect(self.accept)
        buttons.addWidget(copy_button, 0, 0)
        buttons.addWidget(close_button, 0, 1)
        layout.addLayout(buttons)

    def set_code(self, code: str) -> None:
        self._code = code
        self.code_label.setText(code)

    def set_remaining(self, remaining: int) -> None:
        self.progress.setValue(remaining)
        self.remaining_label.setText(f"Code changes in {remaining} s")

    def copy_code(self) -> None:
        if self._code:
            QApplication.clipboard().setText(self._code)
