# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
from PyQt5.QtWidgets import (
    QDialog,
    QGridLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from core.ui.widgets import make_button, make_muted_label


class InitDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Initialize Storage")
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        info = QLabel(
            "Create the encrypted secret store for this account. The master "
            "password encrypts the file with GPG and is not saved anywhere."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        group = QGroupBox("Master password")
        grid = QGridLayout(group)
        grid.setSpacing(8)

        grid.addWidget(QLabel("Password"), 0, 0)
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("At least 8 characters")
        grid.addWidget(self.password_input, 0, 1)

        grid.addWidget(QLabel("Repeat"), 1, 0)
        self.confirm_input = QLineEdit()
        self.confirm_input.setEchoMode(QLineEdit.Password)
        self.confirm_input.setPlaceholderText("Repeat the password")
        grid.addWidget(self.confirm_input, 1, 1)

        layout.addWidget(group)

        warning = QLabel(
            "A lost master password cannot be recovered. Keep an encrypted backup."
        )
        warning.setObjectName("warning")
        warning.setWordWrap(True)
        layout.addWidget(warning)

        buttons = QGridLayout()
        buttons.setSpacing(8)
        cancel = make_button("Cancel", "default", self, 110)
        cancel.clicked.connect(self.reject)
        confirm = make_button("Create", "primary", self, 110)
        confirm.setDefault(True)
        confirm.clicked.connect(self.check_and_accept)
        buttons.addWidget(cancel, 0, 0)
        buttons.addWidget(confirm, 0, 1)
        layout.addLayout(buttons)

    def check_and_accept(self) -> None:
        password = self.password_input.text()
        if len(password) < 8:
            QMessageBox.warning(self, "Password", "Use at least 8 characters.")
            return
        if "\n" in password or "\r" in password:
            QMessageBox.warning(self, "Password", "The password cannot contain line breaks.")
            return
        if password != self.confirm_input.text():
            QMessageBox.warning(self, "Password", "The passwords do not match.")
            return
        self.accept()

    def get_password(self) -> str:
        return self.password_input.text()
