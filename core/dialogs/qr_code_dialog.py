# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
import subprocess
from typing import Optional

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QApplication,
    QDialog,
    QGridLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QVBoxLayout,
)

from core.ui.theme import ModernStyle, ThemeManager
from core.ui.widgets import make_button


def build_uri(service: str, secret: str) -> str:
    return f"otpauth://totp/{service}?secret={secret}&issuer=Smart2FA"


def render_qr(text: str) -> Optional[str]:
    try:
        result = subprocess.run(
            ["qrencode", "-t", "utf8", text],
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return None
    if result.returncode != 0 or not result.stdout:
        return None
    return result.stdout


class QRCodeDialog(QDialog):

    def __init__(self, parent=None, service: str = "", secret: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle(f"QR Code - {service}")
        self.setMinimumWidth(460)
        self._service = service
        self._secret = secret
        self._uri = build_uri(service, secret)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel(f"Import into an authenticator: {service}")
        title.setWordWrap(True)
        layout.addWidget(title)

        qr_text = render_qr(self._uri)
        if qr_text:
            qr_label = QLabel(qr_text)
            qr_label.setFont(QFont("DejaVu Sans Mono", 8))
            qr_label.setAlignment(Qt.AlignCenter)
            qr_label.setStyleSheet(
                f"QLabel {{ background-color: {ThemeManager.colors()['fg_light']};"
                f" color: {ThemeManager.colors()['bg_dark']}; padding: 10px;"
                f" border-radius: 6px; }}"
            )
            layout.addWidget(qr_label)
        else:
            missing = QLabel(
                "qrencode is not installed, the URI below can be copied manually."
            )
            missing.setObjectName("warning")
            missing.setWordWrap(True)
            layout.addWidget(missing)

        secret_group = QGroupBox("TOTP secret")
        secret_layout = QVBoxLayout(secret_group)
        self.secret_display = QLineEdit(secret)
        self.secret_display.setReadOnly(True)
        self.secret_display.setFont(QFont("DejaVu Sans Mono", 10))
        secret_layout.addWidget(self.secret_display)
        layout.addWidget(secret_group)

        uri_group = QGroupBox("otpauth URI")
        uri_layout = QVBoxLayout(uri_group)
        self.uri_display = QLineEdit(self._uri)
        self.uri_display.setReadOnly(True)
        self.uri_display.setFont(QFont("DejaVu Sans Mono", 9))
        uri_layout.addWidget(self.uri_display)
        layout.addWidget(uri_group)

        buttons = QGridLayout()
        buttons.setSpacing(8)
        copy_secret = make_button("Copy secret", "default", self, 120)
        copy_secret.clicked.connect(self.copy_secret)
        copy_uri = make_button("Copy URI", "default", self, 110)
        copy_uri.clicked.connect(self.copy_uri)
        close = make_button("Close", "primary", self, 110)
        close.setDefault(True)
        close.clicked.connect(self.accept)
        buttons.addWidget(copy_secret, 0, 0)
        buttons.addWidget(copy_uri, 0, 1)
        buttons.addWidget(close, 0, 2)
        layout.addLayout(buttons)

    def copy_secret(self) -> None:
        QApplication.clipboard().setText(self._secret)

    def copy_uri(self) -> None:
        QApplication.clipboard().setText(self._uri)
