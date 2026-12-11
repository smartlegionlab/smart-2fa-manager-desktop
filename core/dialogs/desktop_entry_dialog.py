# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
from typing import Optional

from PyQt5.QtWidgets import (
    QCheckBox,
    QDialog,
    QGridLayout,
    QGroupBox,
    QLabel,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from core.managers import desktop_entry
from core.ui.widgets import make_button, make_muted_label


class DesktopEntryDialog(QDialog):

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Desktop Integration")
        self.setMinimumWidth(560)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        info = QLabel(
            "Entries are written to the application menu and to the desktop. "
            "Every file created here contains a marked field and is removed by "
            "the uninstaller."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        details = QGroupBox("Paths")
        details_layout = QGridLayout(details)
        details_layout.setSpacing(6)
        details_layout.addWidget(make_muted_label("Menu"), 0, 0)
        details_layout.addWidget(make_muted_label(str(desktop_entry.menu_entry_path())), 0, 1)
        details_layout.addWidget(make_muted_label("Desktop"), 1, 0)
        details_layout.addWidget(make_muted_label(str(desktop_entry.desktop_entry_path())), 1, 1)
        details_layout.addWidget(make_muted_label("Exec"), 2, 0)
        details_layout.addWidget(make_muted_label(desktop_entry.launcher_command()), 2, 1)
        details_layout.addWidget(make_muted_label("Icon"), 3, 0)
        details_layout.addWidget(make_muted_label(desktop_entry.icon_path()), 3, 1)
        layout.addWidget(details)

        options = QGroupBox("Create")
        options_layout = QVBoxLayout(options)
        self.menu_checkbox = QCheckBox("Application menu entry")
        self.menu_checkbox.setChecked(not desktop_entry.menu_entry_path().exists())
        self.menu_checkbox.setEnabled(not desktop_entry.menu_entry_path().exists())
        self.desktop_checkbox = QCheckBox("Desktop shortcut")
        self.desktop_checkbox.setChecked(False)
        self.desktop_checkbox.setEnabled(not desktop_entry.desktop_entry_path().exists())
        options_layout.addWidget(self.menu_checkbox)
        options_layout.addWidget(self.desktop_checkbox)
        layout.addWidget(options)

        existing = desktop_entry.existing_entries()
        self.status_label = make_muted_label(
            "Existing entries: " + ", ".join(item.name for item in existing)
            if existing else "No entries created yet."
        )
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        buttons = QGridLayout()
        buttons.setSpacing(8)
        create = make_button("Create", "primary", self, 120)
        create.clicked.connect(self.create_entries)
        remove = make_button("Remove entries", "danger", self, 140)
        remove.clicked.connect(self.remove_entries)
        close = make_button("Close", "default", self, 110)
        close.clicked.connect(self.accept)
        buttons.addWidget(create, 0, 0)
        buttons.addWidget(remove, 0, 1)
        buttons.addWidget(close, 0, 2)
        layout.addLayout(buttons)

    def create_entries(self) -> None:
        created = []
        errors = []
        if self.menu_checkbox.isChecked() and self.menu_checkbox.isEnabled():
            if desktop_entry.create_menu_entry():
                created.append(str(desktop_entry.menu_entry_path()))
            else:
                errors.append(str(desktop_entry.menu_entry_path()))
        if self.desktop_checkbox.isChecked() and self.desktop_checkbox.isEnabled():
            if desktop_entry.create_desktop_shortcut():
                created.append(str(desktop_entry.desktop_entry_path()))
            else:
                errors.append(str(desktop_entry.desktop_entry_path()))

        desktop_entry.refresh_menu_cache()

        if created and not errors:
            QMessageBox.information(self, "Desktop Entry", "Created:\n" + "\n".join(created))
            self.accept()
        elif created and errors:
            QMessageBox.warning(
                self,
                "Desktop Entry",
                "Created:\n" + "\n".join(created) + "\n\nNot created:\n" + "\n".join(errors),
            )
        elif errors:
            QMessageBox.critical(
                self, "Desktop Entry", "Nothing was created:\n" + "\n".join(errors)
            )

    def remove_entries(self) -> None:
        existing = desktop_entry.existing_entries()
        if not existing:
            QMessageBox.information(self, "Desktop Entry", "Nothing to remove.")
            return
        answer = QMessageBox.question(
            self,
            "Remove entries",
            "Remove these files?\n" + "\n".join(str(item) for item in existing),
            QMessageBox.Yes | QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        removed = [str(item) for item in existing if desktop_entry.remove_entry(item)]
        desktop_entry.refresh_menu_cache()
        QMessageBox.information(
            self,
            "Desktop Entry",
            "Removed:\n" + "\n".join(removed) if removed else "No file was removed.",
        )
        self.accept()
