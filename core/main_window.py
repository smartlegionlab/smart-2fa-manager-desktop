# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
import time
from pathlib import Path
from typing import Dict, Optional

from PyQt5.QtCore import QTimer, pyqtSignal
from PyQt5.QtWidgets import (
    QAction,
    QApplication,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QVBoxLayout,
    QWidget,
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QFont

from core.dialogs.about_dialog import about_dialog, help_dialog
from core.dialogs.add_service_dialog import AddServiceDialog
from core.dialogs.backup_dialog import BackupDialog
from core.dialogs.backup_restore_dialog import BackupRestoreDialog
from core.dialogs.desktop_entry_dialog import DesktopEntryDialog
from core.dialogs.get_code_dialog import GetCodeDialog
from core.dialogs.init_dialog import InitDialog
from core.dialogs.qr_code_dialog import QRCodeDialog
from core.dialogs.unlock_dialog import UnlockDialog
from core.managers.totp_manager import TOTP_PERIOD, TOTPManager, dependency_state
from core.managers.unlock_guard import MAX_FAILURES, UnlockGuard
from core.ui.icons import app_icon
from core.ui.theme import ModernStyle, ThemeManager
from core.ui.widgets import (
    PanelHeader,
    StatsBar,
    copy_sensitive,
    make_button,
    make_muted_label,
)

COLUMN_SERVICE = 0
COLUMN_CODE = 1
COLUMN_ACTIONS = 2

TICK_INTERVAL_MS = 250
HOT_SECONDS = 10
CRITICAL_SECONDS = 5


class MainWindow(QMainWindow):
    lock_state_changed = pyqtSignal(bool)

    def __init__(self) -> None:
        super().__init__()
        self.totp_manager = TOTPManager()
        self.unlock_guard = UnlockGuard()
        self.secrets: Dict[str, str] = {}
        self.codes: Dict[str, Optional[str]] = {}
        self.is_unlocked = False
        self._current_window: Optional[int] = None
        self._remaining = TOTP_PERIOD
        self._code_dialog: Optional[GetCodeDialog] = None
        self._code_dialog_service: Optional[str] = None

        self.setWindowTitle("Smart 2FA Manager")
        self.setWindowIcon(app_icon())
        self.resize(940, 620)
        self.setMinimumSize(780, 520)

        self.setup_ui()
        self.setup_menu()
        self.update_storage_stat()
        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(TICK_INTERVAL_MS)
        self._tick_timer.timeout.connect(self.on_tick)

        QTimer.singleShot(0, self.startup_flow)

    def setup_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(16, 16, 16, 12)
        layout.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(10)

        title = QLabel("Smart 2FA Manager")
        title_font = QFont(ModernStyle.FONT_FAMILY, 16)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setStyleSheet(f"QLabel {{ color: {ModernStyle.PRIMARY}; }}")
        header.addWidget(title)

        header.addStretch(1)

        self.status_dot = QFrame()
        self.status_dot.setFixedSize(10, 10)
        header.addWidget(self.status_dot)

        self.status_label = QLabel("Locked")
        header.addWidget(self.status_label)

        layout.addLayout(header)

        self.stats = StatsBar()
        self.stats.set_value("services", "0")
        self.stats.set_value("window", "locked")
        self.stats.set_value("storage", "not created")
        layout.addWidget(self.stats)

        window_frame = QFrame()
        window_frame.setObjectName("card")
        window_layout = QVBoxLayout(window_frame)
        window_layout.setContentsMargins(14, 10, 14, 10)
        window_layout.setSpacing(8)

        window_row = QHBoxLayout()
        window_row.setSpacing(10)
        window_row.addWidget(make_muted_label("Current code window"))
        self.countdown_label = QLabel("30 s")
        self.countdown_label.setStyleSheet(
            f"QLabel {{ color: {ThemeManager.colors()['fg_light']};"
            f" font-family: {ModernStyle.MONOSPACE_FAMILY}; font-weight: bold; }}"
        )
        window_row.addWidget(self.countdown_label)
        window_row.addStretch(1)
        self.auto_refresh_label = make_muted_label("")
        window_row.addWidget(self.auto_refresh_label)
        window_layout.addLayout(window_row)

        self.window_progress = QProgressBar()
        self.window_progress.setRange(0, TOTP_PERIOD)
        self.window_progress.setValue(TOTP_PERIOD)
        self.window_progress.setTextVisible(False)
        self.window_progress.setStyleSheet(
            ThemeManager.progress_style(ThemeManager.colors()["success"])
        )
        window_layout.addWidget(self.window_progress)
        layout.addWidget(window_frame)

        self.services_header = PanelHeader("SERVICES")
        self.refresh_button = make_button("Refresh now", "default", self, 110)
        self.refresh_button.clicked.connect(self.refresh_codes)
        self.services_header.add_widget(self.refresh_button)
        layout.addWidget(self.services_header)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Service", "Current code", "Actions"])
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(38)
        header_view = self.table.horizontalHeader()
        header_view.setSectionResizeMode(COLUMN_SERVICE, QHeaderView.Stretch)
        header_view.setSectionResizeMode(COLUMN_CODE, QHeaderView.ResizeToContents)
        header_view.setSectionResizeMode(COLUMN_ACTIONS, QHeaderView.ResizeToContents)
        self.table.itemDoubleClicked.connect(self.open_selected_code_dialog)
        layout.addWidget(self.table, 1)

        actions = QGridLayout()
        actions.setSpacing(8)
        self.btn_add = make_button("Add service", "success", self, 140)
        self.btn_add.clicked.connect(self.add_service)
        self.btn_lock = make_button("Lock", "default", self, 110)
        self.btn_lock.clicked.connect(self.lock_storage)
        self.btn_backup = make_button("Backup", "default", self, 110)
        self.btn_backup.clicked.connect(self.open_backup_dialog)
        self.btn_restore = make_button("Restore", "default", self, 110)
        self.btn_restore.clicked.connect(self.restore_backup)
        actions.addWidget(self.btn_add, 0, 0)
        actions.addWidget(self.btn_lock, 0, 1)
        actions.addWidget(self.btn_backup, 0, 2)
        actions.addWidget(self.btn_restore, 0, 3)
        actions.setColumnStretch(4, 1)
        layout.addLayout(actions)

        self.statusBar().showMessage("Ready")
        self._set_unlocked(False)
        self._update_dot()

    def setup_menu(self) -> None:
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("File")

        self.desktop_entry_action = QAction("Desktop Integration...", self)
        self.desktop_entry_action.triggered.connect(self.open_desktop_entry_dialog)
        file_menu.addAction(self.desktop_entry_action)
        file_menu.addSeparator()

        lock_action = QAction("Lock", self)
        lock_action.setShortcut("Ctrl+L")
        lock_action.triggered.connect(self.lock_storage)
        file_menu.addAction(lock_action)

        exit_action = QAction("Exit", self)
        exit_action.setShortcut("Ctrl+E")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        services_menu = menu_bar.addMenu("Services")

        add_action = QAction("Add service", self)
        add_action.setShortcut("Ctrl+N")
        add_action.triggered.connect(self.add_service)
        services_menu.addAction(add_action)

        refresh_action = QAction("Refresh codes", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self.refresh_codes)
        services_menu.addAction(refresh_action)

        services_menu.addSeparator()

        backup_action = QAction("Backups...", self)
        backup_action.setShortcut("Ctrl+B")
        backup_action.triggered.connect(self.open_backup_dialog)
        services_menu.addAction(backup_action)

        restore_action = QAction("Restore from backup...", self)
        restore_action.setShortcut("Ctrl+Shift+R")
        restore_action.triggered.connect(self.restore_backup)
        services_menu.addAction(restore_action)

        help_menu = menu_bar.addMenu("Help")

        help_action = QAction("Help", self)
        help_action.setShortcut("Ctrl+/")
        help_action.triggered.connect(self.show_help)
        help_menu.addAction(help_action)

        about_action = QAction("About", self)
        about_action.setShortcut("F1")
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

        self.copy_action = QAction(self)
        self.copy_action.setShortcut("Ctrl+C")
        self.copy_action.triggered.connect(self.copy_selected_code)
        self.addAction(self.copy_action)

        self.code_action = QAction(self)
        self.code_action.setShortcut("Ctrl+G")
        self.code_action.triggered.connect(self.open_selected_code_dialog)
        self.addAction(self.code_action)

        self.qr_action = QAction(self)
        self.qr_action.setShortcut("Ctrl+Q")
        self.qr_action.triggered.connect(self.show_selected_qr)
        self.addAction(self.qr_action)

        self.delete_action = QAction(self)
        self.delete_action.setShortcut(Qt.Key_Delete)
        self.delete_action.triggered.connect(self.delete_selected_service)
        self.addAction(self.delete_action)

    def startup_flow(self) -> None:
        missing = [name for name, found in dependency_state().items() if not found]
        if missing:
            QMessageBox.critical(
                self,
                "Missing dependencies",
                "The following programs were not found in PATH:\n"
                + "\n".join(missing)
                + "\n\nInstall them with the distribution package manager and restart.",
            )
            QApplication.instance().quit()
            return

        if not self.totp_manager.check_storage_exists():
            self.show_init_dialog()
            return
        remaining = self.unlock_guard.remaining_cooldown()
        if remaining > 0:
            QMessageBox.warning(
                self,
                "Unlock blocked",
                "Too many failed unlock attempts.\n"
                f"Try again in {remaining} second(s).",
            )
            self.close()
            return
        self.show_unlock_dialog()

    def show_init_dialog(self) -> None:
        dialog = InitDialog(self)
        if dialog.exec_() != QDialog.Accepted:
            self.close()
            return
        self.totp_manager.set_password(dialog.get_password())
        if not self.totp_manager.save_secrets({}):
            QMessageBox.critical(self, "Storage", "The storage could not be created.")
            self.close()
            return
        self.unlock_guard.reset()
        self.show_unlock_dialog()

    def show_unlock_dialog(self) -> None:
        while True:
            attempts_left = max(0, MAX_FAILURES - self.unlock_guard.failures())
            dialog = UnlockDialog(
                self,
                path_hint=str(self.totp_manager.storage_path()),
                attempts_left=attempts_left,
            )
            if dialog.exec_() != QDialog.Accepted:
                self.close()
                return
            password = dialog.get_password()
            dialog.clear_password()
            self.totp_manager.set_password(password)
            secrets = self.totp_manager.load_secrets()
            if secrets is None:
                failures = self.unlock_guard.record_failure()
                if failures >= MAX_FAILURES:
                    QMessageBox.critical(
                        self,
                        "Unlock",
                        "Too many failed attempts. The application will close.\n"
                        "Try again in 60 seconds.",
                    )
                    self.totp_manager.clear_password()
                    self.secrets = {}
                    self.close()
                    return
                QMessageBox.critical(
                    self,
                    "Unlock",
                    "Wrong password or the storage cannot be decrypted.\n"
                    f"Attempts left: {MAX_FAILURES - failures}.",
                )
                continue
            self.unlock_guard.reset()
            self.secrets = secrets
            self._set_unlocked(True)
            self.build_table()
            self.refresh_codes()
            self._tick_timer.start()
            self.statusBar().showMessage(f"{len(self.secrets)} service(s) loaded", 4000)
            return

    def lock_storage(self) -> None:
        self._tick_timer.stop()
        self.totp_manager.clear_password()
        self.secrets = {}
        self.codes = {}
        self._current_window = None
        self.table.setRowCount(0)
        self._set_unlocked(False)
        self.statusBar().showMessage("Storage locked", 3000)
        self.show_unlock_dialog()

    def _set_unlocked(self, unlocked: bool) -> None:
        self.is_unlocked = unlocked
        for widget in (self.btn_add, self.refresh_button, self.btn_backup, self.btn_restore):
            widget.setEnabled(unlocked)
        self.btn_lock.setEnabled(True)
        self.status_label.setText("Unlocked" if unlocked else "Locked")
        self._update_dot()
        self.lock_state_changed.emit(unlocked)
        if not unlocked:
            self.stats.set_value("window", "locked")

    def _update_dot(self) -> None:
        colors = ThemeManager.colors()
        color = colors["accent_green"] if self.is_unlocked else colors["border"]
        self.status_dot.setStyleSheet(
            f"QFrame {{ background-color: {color}; border-radius: 5px; }}"
        )
        label_color = colors["accent_green"] if self.is_unlocked else colors["fg_medium"]
        self.status_label.setStyleSheet(f"QLabel {{ color: {label_color}; }}")

    def build_table(self) -> None:
        self.table.setRowCount(0)
        for service in sorted(self.secrets):
            row = self.table.rowCount()
            self.table.insertRow(row)

            service_item = QTableWidgetItem(service)
            self.table.setItem(row, COLUMN_SERVICE, service_item)

            code_item = QTableWidgetItem("------")
            code_item.setTextAlignment(Qt.AlignCenter)
            code_item.setFont(QFont("DejaVu Sans Mono", 12, QFont.Bold))
            self.table.setItem(row, COLUMN_CODE, code_item)

            self.table.setCellWidget(row, COLUMN_ACTIONS, self.build_actions(service))
        self.stats.set_value("services", str(len(self.secrets)))

    def build_actions(self, service: str) -> QWidget:
        container = QWidget()
        row = QHBoxLayout(container)
        row.setContentsMargins(4, 2, 4, 2)
        row.setSpacing(6)

        copy_button = make_button("Copy", "default", container, 70)
        copy_button.clicked.connect(lambda: self.copy_code(service))
        row.addWidget(copy_button)

        code_button = make_button("Code", "default", container, 70)
        code_button.clicked.connect(lambda: self.open_code_dialog(service))
        row.addWidget(code_button)

        qr_button = make_button("QR", "warning", container, 56)
        qr_button.clicked.connect(lambda: self.show_qr_dialog(service))
        row.addWidget(qr_button)

        edit_button = make_button("Edit", "default", container, 60)
        edit_button.clicked.connect(lambda: self.edit_service(service))
        row.addWidget(edit_button)

        delete_button = make_button("Delete", "danger", container, 76)
        delete_button.clicked.connect(lambda: self.delete_service(service))
        row.addWidget(delete_button)
        return container

    def selected_service(self) -> Optional[str]:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, COLUMN_SERVICE)
        return item.text() if item is not None else None

    def on_tick(self) -> None:
        if not self.is_unlocked:
            return
        timestamp = int(time.time())
        window = timestamp // TOTP_PERIOD
        remaining = TOTP_PERIOD - (timestamp % TOTP_PERIOD)
        self._remaining = remaining

        if window != self._current_window:
            self._current_window = window
            self.update_codes()

        self.update_countdown(remaining)

    def update_codes(self) -> None:
        if not self.is_unlocked:
            return
        self.codes = self.totp_manager.generate_many(self.secrets)
        for row in range(self.table.rowCount()):
            service_item = self.table.item(row, COLUMN_SERVICE)
            if service_item is None:
                continue
            code = self.codes.get(service_item.text())
            code_item = self.table.item(row, COLUMN_CODE)
            if code_item is None:
                continue
            colors = ThemeManager.colors()
            if code is None:
                code_item.setText("ERROR")
                code_item.setForeground(QColor(ModernStyle.DANGER))
                continue
            code_item.setText(code)
            code_item.setForeground(QColor(colors["fg_light"]))
        if self._code_dialog is not None and self._code_dialog_service:
            new_code = self.codes.get(self._code_dialog_service)
            if new_code:
                self._code_dialog.set_code(new_code)

    def update_countdown(self, remaining: int) -> None:
        colors = ThemeManager.colors()
        if remaining <= CRITICAL_SECONDS:
            color = ModernStyle.DANGER
            label_color = ModernStyle.DANGER
        elif remaining <= HOT_SECONDS:
            color = ModernStyle.WARNING
            label_color = colors["accent_yellow"]
        else:
            color = colors["success"]
            label_color = colors["fg_light"]

        self.countdown_label.setText(f"{remaining:2d} s")
        self.countdown_label.setStyleSheet(
            f"QLabel {{ color: {label_color};"
            f" font-family: {ModernStyle.MONOSPACE_FAMILY}; font-weight: bold; }}"
        )
        self.window_progress.setValue(remaining)
        self.window_progress.setStyleSheet(ThemeManager.progress_style(color))
        self.stats.set_value("window", f"{remaining} s")
        self.auto_refresh_label.setText(
            "Codes refresh automatically on the window boundary"
        )
        if self._code_dialog is not None:
            self._code_dialog.set_remaining(remaining)

    def refresh_codes(self) -> None:
        if not self.is_unlocked:
            return
        self.update_codes()
        self.update_countdown(self._remaining)
        self.statusBar().showMessage("Codes refreshed", 2000)

    def copy_code(self, service: str) -> None:
        code = self.codes.get(service)
        if not code:
            self.statusBar().showMessage(f"No code for {service}", 2000)
            return
        copy_sensitive(code)
        self.statusBar().showMessage(f"Code for {service} copied, clears in 30 s", 2000)

    def copy_selected_code(self) -> None:
        service = self.selected_service()
        if service:
            self.copy_code(service)

    def open_code_dialog(self, service: str) -> None:
        code = self.codes.get(service)
        if self._code_dialog is not None:
            self._code_dialog.close()
        dialog = GetCodeDialog(self, service, code or "------", self._remaining)
        dialog.setAttribute(Qt.WA_DeleteOnClose, True)
        dialog.finished.connect(self.on_code_dialog_closed)
        self._code_dialog = dialog
        self._code_dialog_service = service
        dialog.show()

    def on_code_dialog_closed(self, _result: int) -> None:
        self._code_dialog = None
        self._code_dialog_service = None

    def open_selected_code_dialog(self, *_args) -> None:
        service = self.selected_service()
        if service:
            self.open_code_dialog(service)

    def show_qr_dialog(self, service: str) -> None:
        secret = self.secrets.get(service)
        if not secret:
            return
        QRCodeDialog(self, service, secret).exec_()

    def show_selected_qr(self) -> None:
        service = self.selected_service()
        if service:
            self.show_qr_dialog(service)

    def add_service(self) -> None:
        if not self.is_unlocked:
            return
        dialog = AddServiceDialog(self)
        if dialog.exec_() != QDialog.Accepted:
            return
        service, secret = dialog.get_values()
        if service in self.secrets:
            answer = QMessageBox.question(
                self,
                "Service exists",
                f"{service} already exists. Overwrite the secret?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return
        self.secrets[service] = secret
        if not self.totp_manager.save_secrets(self.secrets):
            QMessageBox.critical(self, "Storage", "The secret store could not be saved.")
            return
        self.build_table()
        self.refresh_codes()
        self.select_service(service)
        self.statusBar().showMessage(f"{service} saved", 3000)

    def edit_service(self, service: str) -> None:
        secret = self.secrets.get(service)
        if secret is None:
            return
        dialog = AddServiceDialog(self, service, secret, title=f"Edit {service}")
        if dialog.exec_() != QDialog.Accepted:
            return
        updated_name, updated_secret = dialog.get_values()
        if updated_name != service and updated_name in self.secrets:
            QMessageBox.warning(
                self,
                "Service exists",
                f"{updated_name} already exists. Choose another name.",
            )
            return
        if updated_name != service:
            del self.secrets[service]
        self.secrets[updated_name] = updated_secret
        if not self.totp_manager.save_secrets(self.secrets):
            QMessageBox.critical(self, "Storage", "The secret store could not be saved.")
            return
        self.build_table()
        self.refresh_codes()
        self.select_service(updated_name)
        self.statusBar().showMessage(f"{updated_name} updated", 3000)

    def delete_service(self, service: str) -> None:
        if service not in self.secrets:
            return
        answer = QMessageBox.question(
            self,
            "Delete service",
            f"Delete {service}? This removes the secret from the store.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        self.secrets.pop(service, None)
        if not self.totp_manager.save_secrets(self.secrets):
            QMessageBox.critical(self, "Storage", "The secret store could not be saved.")
            return
        self.build_table()
        self.refresh_codes()
        self.statusBar().showMessage(f"{service} deleted", 3000)

    def delete_selected_service(self) -> None:
        service = self.selected_service()
        if service:
            self.delete_service(service)

    def select_service(self, service: str) -> None:
        for row in range(self.table.rowCount()):
            item = self.table.item(row, COLUMN_SERVICE)
            if item is not None and item.text() == service:
                self.table.selectRow(row)
                return

    def open_backup_dialog(self) -> None:
        if not self.is_unlocked:
            return
        BackupDialog(self.totp_manager, self).exec_()
        self.update_storage_stat()

    def restore_backup(self) -> None:
        dialog = BackupRestoreDialog(self)
        if dialog.exec_() != QDialog.Accepted:
            return
        backup_file, password = dialog.get_values()
        if not backup_file:
            return
        if not self.totp_manager.restore_from_backup(Path(backup_file), password):
            QMessageBox.critical(
                self,
                "Restore",
                "The backup could not be decrypted with this password.",
            )
            return
        QMessageBox.information(
            self,
            "Restore",
            "The store was restored. Unlock it with the password of the backup.",
        )
        self.totp_manager.clear_password()
        self._set_unlocked(False)
        self._tick_timer.stop()
        self.unlock_guard.reset()
        self.show_unlock_dialog()

    def open_desktop_entry_dialog(self) -> None:
        DesktopEntryDialog(self).exec_()

    def show_help(self) -> None:
        help_dialog(self).exec_()

    def show_about(self) -> None:
        about_dialog(self).exec_()

    def update_storage_stat(self) -> None:
        path = self.totp_manager.storage_path()
        if not path.exists():
            self.stats.set_value("storage", "not created")
            return
        count = self.totp_manager.backup_count()
        self.stats.set_value("storage", f"{count} backup(s)")

    def apply_theme(self, mode: str) -> None:
        application = QApplication.instance()
        if application is None:
            return
        ThemeManager.apply(application, mode)
        self.stats.restyle()
        self._update_dot()
        self.update_countdown(self._remaining)
        self.update_codes()

    def closeEvent(self, event) -> None:
        if self.is_unlocked:
            answer = QMessageBox.question(
                self,
                "Exit",
                "Exit Smart 2FA Manager?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                event.ignore()
                return
        self._tick_timer.stop()
        self.totp_manager.clear_password()
        event.accept()
