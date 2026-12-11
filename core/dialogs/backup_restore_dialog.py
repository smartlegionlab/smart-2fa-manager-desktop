# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
from pathlib import Path
from typing import Optional, Tuple

from PyQt5.QtWidgets import (
    QDialog,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from core.managers.totp_manager import BACKUP_DIR
from core.ui.widgets import make_button, make_muted_label


class BackupRestoreDialog(QDialog):

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Restore from Backup")
        self.setMinimumWidth(520)
        self._backup_file: Optional[str] = None

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        info = QLabel(
            "The selected backup is decrypted with the password typed below and "
            "written over the current secret store. The store keeps the backup "
            "content and the new password."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        file_group = QGroupBox("Backup file")
        file_layout = QGridLayout(file_group)
        file_layout.setSpacing(8)
        self.file_label = make_muted_label("No file selected")
        file_layout.addWidget(self.file_label, 0, 0)
        browse = make_button("Browse", "default", self, 110)
        browse.clicked.connect(self.browse_file)
        file_layout.addWidget(browse, 0, 1)
        layout.addWidget(file_group)

        password_group = QGroupBox("Password of the backup")
        password_layout = QVBoxLayout(password_group)
        self.new_password = QLineEdit()
        self.new_password.setEchoMode(QLineEdit.Password)
        self.new_password.setPlaceholderText("Password of the selected backup")
        password_layout.addWidget(self.new_password)
        layout.addWidget(password_group)

        warning = QLabel("The current secret store is replaced after a successful decrypt.")
        warning.setObjectName("warning")
        warning.setWordWrap(True)
        layout.addWidget(warning)

        buttons = QGridLayout()
        buttons.setSpacing(8)
        cancel = make_button("Cancel", "default", self, 110)
        cancel.clicked.connect(self.reject)
        restore = make_button("Restore", "danger", self, 110)
        restore.setDefault(True)
        restore.clicked.connect(self.check_and_accept)
        buttons.addWidget(cancel, 0, 0)
        buttons.addWidget(restore, 0, 1)
        layout.addLayout(buttons)

    def browse_file(self) -> None:
        start = str(BACKUP_DIR) if BACKUP_DIR.exists() else str(Path.home())
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Backup File",
            start,
            "GPG files (*.gpg);;All files (*)",
        )
        if file_path:
            self._backup_file = file_path
            self.file_label.setText(file_path)

    def check_and_accept(self) -> None:
        if not self._backup_file:
            QMessageBox.warning(self, "Backup", "Select a backup file first.")
            return
        if not self.new_password.text():
            QMessageBox.warning(self, "Password", "Enter the backup password.")
            return
        self.accept()

    def get_values(self) -> Tuple[Optional[str], str]:
        return self._backup_file, self.new_password.text()
