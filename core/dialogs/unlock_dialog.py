# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
from PyQt5.QtWidgets import QDialog, QGridLayout, QLabel, QLineEdit, QVBoxLayout

from core.ui.widgets import make_button, make_muted_label


class UnlockDialog(QDialog):

    def __init__(self, parent=None, path_hint: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle("Unlock Storage")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        info = QLabel("Enter the master password to decrypt the secret store.")
        info.setWordWrap(True)
        layout.addWidget(info)

        if path_hint:
            layout.addWidget(make_muted_label(path_hint))

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("Master password")
        layout.addWidget(self.password_input)

        buttons = QGridLayout()
        buttons.setSpacing(8)
        cancel = make_button("Exit", "default", self, 110)
        cancel.clicked.connect(self.reject)
        unlock = make_button("Unlock", "primary", self, 110)
        unlock.setDefault(True)
        unlock.clicked.connect(self.accept)
        buttons.addWidget(cancel, 0, 0)
        buttons.addWidget(unlock, 0, 1)
        layout.addLayout(buttons)

    def get_password(self) -> str:
        return self.password_input.text()
