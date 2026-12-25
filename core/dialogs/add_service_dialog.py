# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
import re
from typing import Tuple
from urllib.parse import unquote

from PyQt5.QtWidgets import (
    QDialog,
    QGridLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from core.ui.widgets import make_button

OTPAUTH_PATTERN = re.compile(r"^otpauth://totp/([^?]+)\?.*?secret=([A-Za-z2-7]+)", re.IGNORECASE)
BASE32_PATTERN = re.compile(r"^[A-Z2-7]+$")
CONTROL_PATTERN = re.compile(r"[\x00-\x1f\x7f]")


def normalize_service(value: str) -> str:
    return re.sub(r"\s+", "_", value.strip()).lower()


def normalize_secret(value: str) -> str:
    return "".join(value.split()).upper()


class AddServiceDialog(QDialog):

    def __init__(self, parent=None, service: str = "", secret: str = "",
                 title: str = "Add Service") -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(480)
        self._original_service = service

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        group = QGroupBox("Service")
        grid = QGridLayout(group)
        grid.setSpacing(8)

        grid.addWidget(QLabel("Name"), 0, 0)
        self.service_input = QLineEdit(service)
        self.service_input.setPlaceholderText("github, google, aws")
        grid.addWidget(self.service_input, 0, 1)

        grid.addWidget(QLabel("Secret"), 1, 0)
        self.secret_input = QLineEdit(secret)
        self.secret_input.setPlaceholderText("Base32 secret or otpauth:// URI")
        grid.addWidget(self.secret_input, 1, 1)

        layout.addWidget(group)

        hint = QLabel(
            "The name is lowercased and spaces become underscores; ':' is not "
            "allowed. The secret is case insensitive and spaces are removed. A "
            "full otpauth:// URI can be pasted into the secret field."
        )
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        buttons = QGridLayout()
        buttons.setSpacing(8)
        cancel = make_button("Cancel", "default", self, 110)
        cancel.clicked.connect(self.reject)
        confirm = make_button("Save", "primary", self, 110)
        confirm.setDefault(True)
        confirm.clicked.connect(self.check_and_accept)
        buttons.addWidget(cancel, 0, 0)
        buttons.addWidget(confirm, 0, 1)
        layout.addLayout(buttons)

    def check_and_accept(self) -> None:
        service, secret = self.read_values()
        if not service:
            QMessageBox.warning(self, "Service", "The service name cannot be empty.")
            return
        if ":" in service or CONTROL_PATTERN.search(service):
            QMessageBox.warning(
                self,
                "Service",
                "The service name cannot contain ':' or control characters.",
            )
            return
        if len(secret) < 8 or not BASE32_PATTERN.match(secret):
            QMessageBox.warning(
                self,
                "Secret",
                "The secret must be a base32 string of at least 8 characters "
                "(letters A-Z and digits 2-7).",
            )
            return
        self.accept()

    def read_values(self) -> Tuple[str, str]:
        raw_secret = self.secret_input.text().strip()
        service = normalize_service(self.service_input.text())
        match = OTPAUTH_PATTERN.match(raw_secret)
        if match:
            label = unquote(match.group(1)).strip()
            if not service:
                service = normalize_service(label.replace(":", "_"))
            return service, match.group(2).upper()
        return service, normalize_secret(raw_secret)

    def get_values(self) -> Tuple[str, str]:
        return self.read_values()

    def original_service(self) -> str:
        return self._original_service
