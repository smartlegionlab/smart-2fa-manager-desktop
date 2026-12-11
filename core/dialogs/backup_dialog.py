# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
from typing import List, Optional

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QGridLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.managers.totp_manager import BackupEntry, TOTPManager
from core.ui.widgets import make_button, make_muted_label


class BackupDialog(QDialog):

    def __init__(self, manager: TOTPManager,
                 parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._manager = manager
        self.setWindowTitle("Encrypted Backups")
        self.setMinimumSize(640, 420)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        info = QLabel(
            "Every backup is a full copy of the secret store encrypted with the "
            "current master password. The newest file is shown first."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["File", "Created", "Size"])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        layout.addWidget(self.table, 1)

        self.status_label = make_muted_label("")
        layout.addWidget(self.status_label)

        buttons = QGridLayout()
        buttons.setSpacing(8)
        create = make_button("Create backup", "success", self, 150)
        create.clicked.connect(self.create_backup)
        delete = make_button("Delete selected", "danger", self, 150)
        delete.clicked.connect(self.delete_selected)
        close = make_button("Close", "primary", self, 110)
        close.setDefault(True)
        close.clicked.connect(self.accept)
        buttons.addWidget(create, 0, 0)
        buttons.addWidget(delete, 0, 1)
        buttons.setColumnStretch(2, 1)
        buttons.addWidget(close, 0, 3)
        layout.addLayout(buttons)

        self._entries: List[BackupEntry] = []
        self.reload()

    def reload(self) -> None:
        self._entries = self._manager.list_backups()
        self.table.setRowCount(0)
        for entry in self._entries:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(entry.short_name))
            self.table.setItem(row, 1, QTableWidgetItem(entry.created_label))
            size_item = QTableWidgetItem(entry.size_label)
            size_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.table.setItem(row, 2, size_item)
        self.status_label.setText(f"{len(self._entries)} backup(s) in the storage directory.")

    def selected_entry(self) -> Optional[BackupEntry]:
        row = self.table.currentRow()
        if 0 <= row < len(self._entries):
            return self._entries[row]
        return None

    def create_backup(self) -> None:
        created = self._manager.create_backup()
        if created is None:
            QMessageBox.critical(self, "Backup", "The backup could not be created.")
            return
        self.reload()
        QMessageBox.information(self, "Backup", f"Created:\n{created}")

    def delete_selected(self) -> None:
        entry = self.selected_entry()
        if entry is None:
            QMessageBox.information(self, "Backup", "Select a backup first.")
            return
        answer = QMessageBox.question(
            self,
            "Delete backup",
            f"Delete {entry.short_name}? This cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        if not self._manager.delete_backup(entry):
            QMessageBox.critical(self, "Backup", "The file could not be removed.")
            return
        self.reload()
