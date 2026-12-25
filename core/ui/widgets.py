# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
from typing import Dict, Optional, Tuple

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .theme import ModernStyle, ThemeManager

ColorTriple = Tuple[str, str, str]

CLIPBOARD_CLEAR_MS = 30000


def copy_sensitive(text: str, timeout_ms: int = CLIPBOARD_CLEAR_MS) -> None:
    clipboard = QApplication.clipboard()
    clipboard.setText(text)

    def clear_if_unchanged() -> None:
        if clipboard.text() == text:
            clipboard.clear()

    QTimer.singleShot(timeout_ms, clear_if_unchanged)


def button_palette(variant: str, colors: Dict[str, str]) -> ColorTriple:
    if variant == "primary":
        return colors["selection"], colors["hover"], "#ffffff"
    if variant == "success":
        return ModernStyle.SUCCESS, ModernStyle.SUCCESS_HOVER, "#ffffff"
    if variant == "danger":
        return ModernStyle.DANGER, ModernStyle.DANGER_HOVER, "#ffffff"
    if variant == "warning":
        return ModernStyle.WARNING, "#e0a800", "#14171b"
    return colors["bg_button"], colors["bg_button_hover"], colors["fg_light"]


def button_style(variant: str = "default", colors: Optional[Dict[str, str]] = None) -> str:
    c = colors or ThemeManager.colors()
    background, hover, foreground = button_palette(variant, c)
    return f"""
        QPushButton {{
            background-color: {background};
            color: {foreground};
            font-weight: bold;
            font-size: 11px;
            padding: 6px 12px;
            border: none;
            border-radius: 4px;
            min-height: 16px;
        }}
        QPushButton:hover {{ background-color: {hover}; }}
        QPushButton:pressed {{ background-color: {c['pressed']}; }}
        QPushButton:disabled {{ background-color: {c['pressed']}; color: {c['disabled_fg']}; }}
    """


def make_button(text: str, variant: str = "default", parent: Optional[QWidget] = None,
                min_width: int = 0) -> QPushButton:
    button = QPushButton(text, parent)
    button.setCursor(Qt.PointingHandCursor)
    button.setStyleSheet(button_style(variant))
    if min_width:
        button.setMinimumWidth(min_width)
    return button


def apply_button_variant(button: QPushButton, variant: str = "default") -> QPushButton:
    button.setCursor(Qt.PointingHandCursor)
    button.setStyleSheet(button_style(variant))
    return button


def make_muted_label(text: str, parent: Optional[QWidget] = None) -> QLabel:
    label = QLabel(text, parent)
    label.setObjectName("muted")
    return label


def make_section_title(text: str, color_key: str = "fg_medium",
                       parent: Optional[QWidget] = None) -> QLabel:
    label = QLabel(text, parent)
    font = QFont(ModernStyle.FONT_FAMILY, 10)
    font.setBold(True)
    font.setLetterSpacing(QFont.AbsoluteSpacing, 1.2)
    label.setFont(font)
    label.setStyleSheet(
        f"QLabel {{ color: {ThemeManager.colors()[color_key]}; background: transparent; }}"
    )
    return label


class PanelHeader(QWidget):
    def __init__(self, title: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(28)
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(2, 0, 2, 0)
        self.layout.setSpacing(8)
        self.title_label = make_section_title(title)
        self.layout.addWidget(self.title_label)
        self.layout.addStretch(1)

    def add_widget(self, widget: QWidget) -> None:
        self.layout.addWidget(widget)


class StatBlock(QWidget):
    def __init__(self, title: str, color_key: str,
                 parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("statBlock")
        self._color_key = color_key
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(2)
        self.title_label = make_section_title(title, color_key)
        self.value_label = QLabel("--")
        self.value_label.setWordWrap(False)
        self.value_label.setStyleSheet(
            f"QLabel {{ color: {ThemeManager.colors()['fg_light']}; font-size: 15px;"
            f" font-weight: bold; background: transparent; }}"
        )
        box.addWidget(self.title_label)
        box.addWidget(self.value_label)

    def set_value(self, value: str) -> None:
        self.value_label.setText(value)

    def restyle(self) -> None:
        self.title_label.setStyleSheet(
            f"QLabel {{ color: {ThemeManager.colors()[self._color_key]};"
            f" background: transparent; }}"
        )
        self.value_label.setStyleSheet(
            f"QLabel {{ color: {ThemeManager.colors()['fg_light']}; font-size: 15px;"
            f" font-weight: bold; background: transparent; }}"
        )


class StatsBar(QFrame):
    FIELDS = (("services", "SERVICES", "accent_blue"),
              ("window", "WINDOW", "accent_green"),
              ("storage", "STORAGE", "accent_purple"))

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        self.blocks: Dict[str, StatBlock] = {}
        self.dividers = []
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 8, 14, 8)
        row.setSpacing(10)
        for position, (key, title, color_key) in enumerate(self.FIELDS):
            block = StatBlock(title, color_key)
            self.blocks[key] = block
            row.addWidget(block, 1)
            if position < len(self.FIELDS) - 1:
                divider = QFrame()
                divider.setFrameShape(QFrame.VLine)
                divider.setFixedWidth(1)
                divider.setStyleSheet(
                    f"QFrame {{ background-color: {ThemeManager.colors()['border']};"
                    f" border: none; }}"
                )
                self.dividers.append(divider)
                row.addWidget(divider)

    def set_value(self, key: str, value: str) -> None:
        block = self.blocks.get(key)
        if block is not None:
            block.set_value(value)

    def restyle(self) -> None:
        border = ThemeManager.colors()["border"]
        for block in self.blocks.values():
            block.restyle()
        for divider in self.dividers:
            divider.setStyleSheet(f"QFrame {{ background-color: {border}; border: none; }}")
