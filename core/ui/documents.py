# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
import html
import re
from typing import Iterable, List, Optional, Tuple

from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from .theme import ModernStyle, ThemeManager

INLINE_PATTERN = re.compile(r"(`[^`]*`|\*\*[^*]+\*\*)")


def document_div(body: str) -> str:
    return (
        f'<div style="font-family: {ModernStyle.FONT_FAMILY}; line-height: 145%;">'
        f"{body}</div>"
    )


def inline_html(text: str) -> str:
    colors = ThemeManager.colors()
    parts: List[str] = []
    for chunk in INLINE_PATTERN.split(text):
        if not chunk:
            continue
        if chunk.startswith("`") and chunk.endswith("`") and len(chunk) > 2:
            snippet = html.escape(chunk[1:-1])
            parts.append(
                f'<span style="background-color: {colors["bg_dark"]};'
                f' color: {colors["accent_yellow"]};'
                f' font-family: {ModernStyle.MONOSPACE_FAMILY};"> {snippet} </span>'
            )
        elif chunk.startswith("**") and chunk.endswith("**") and len(chunk) > 4:
            parts.append(
                f'<b style="color: {colors["fg_light"]};">{html.escape(chunk[2:-2])}</b>'
            )
        else:
            parts.append(html.escape(chunk))
    return "".join(parts)


class MarkdownDocument:

    def __init__(self, text: str) -> None:
        self._lines = text.splitlines()

    def to_html(self) -> str:
        colors = ThemeManager.colors()
        parts = [f'<div style="color: {colors["fg_light"]};">']
        index = 0
        while index < len(self._lines):
            line = self._lines[index].strip()
            if not line:
                index += 1
                continue
            if line.startswith("|"):
                block: List[str] = []
                while index < len(self._lines) and self._lines[index].strip().startswith("|"):
                    block.append(self._lines[index].strip())
                    index += 1
                parts.append(self._table(block))
                continue
            if line.startswith("#"):
                level = len(line) - len(line.lstrip("#"))
                parts.append(self._heading(level, line[level:].strip()))
                index += 1
                continue
            if line.startswith("- "):
                items: List[str] = []
                while index < len(self._lines) and self._lines[index].strip().startswith("- "):
                    items.append(self._lines[index].strip()[2:].strip())
                    index += 1
                parts.append(self._list(items))
                continue
            parts.append(self._paragraph(line))
            index += 1
        parts.append("</div>")
        return "".join(parts)

    @staticmethod
    def _heading(level: int, title: str) -> str:
        colors = ThemeManager.colors()
        if level <= 1:
            return (
                f'<h2 style="color: {colors["selection"]}; font-size: 18px;'
                f' margin-bottom: 8px;">{inline_html(title)}</h2>'
            )
        return (
            f'<h3 style="color: {colors["accent_green"]}; font-size: 13px;'
            f' margin-top: 14px; margin-bottom: 6px;">{inline_html(title)}</h3>'
        )

    @staticmethod
    def _paragraph(text: str) -> str:
        colors = ThemeManager.colors()
        return (
            f'<p style="color: {colors["fg_light"]}; font-size: 12px; margin: 4px 0;">'
            f"{inline_html(text)}</p>"
        )

    @staticmethod
    def _list(items: Iterable[str]) -> str:
        colors = ThemeManager.colors()
        rows = "".join(
            f'<li style="color: {colors["fg_light"]}; font-size: 12px;">'
            f"{inline_html(item)}</li>"
            for item in items
        )
        return f'<ul style="margin: 4px 0 8px 18px;">{rows}</ul>'

    @staticmethod
    def _table(block: List[str]) -> str:
        colors = ThemeManager.colors()
        rows: List[List[str]] = []
        for line in block:
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if cells and all(cell and set(cell) <= set("-: ") for cell in cells):
                continue
            rows.append(cells)
        if not rows:
            return ""
        head = "".join(
            f'<th style="background-color: {colors["bg_light"]};'
            f' color: {colors["fg_medium"]}; text-align: left; padding: 5px;'
            f' font-size: 11px;">{inline_html(cell)}</th>'
            for cell in rows[0]
        )
        body = "".join(
            "<tr>" + "".join(
                f'<td style="color: {colors["fg_light"]}; padding: 5px; font-size: 12px;'
                f' border-top: 1px solid {colors["border"]};">{inline_html(cell)}</td>'
                for cell in row
            ) + "</tr>"
            for row in rows[1:]
        )
        return (
            f'<table cellspacing="0" cellpadding="0" width="100%"'
            f' style="border: 1px solid {colors["border"]}; margin: 6px 0;">'
            f"<tr>{head}</tr>{body}</table>"
        )


class DocumentDialog(QDialog):

    def __init__(self, title: str, content: str,
                 links: Optional[List[Tuple[str, str]]] = None,
                 parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(720, 540)
        self.resize(780, 620)

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(16, 16, 16, 16)
        self.layout.setSpacing(12)

        frame = QFrame()
        frame.setObjectName("card")
        frame_layout = QVBoxLayout(frame)
        frame_layout.setContentsMargins(16, 16, 16, 16)

        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(True)
        self.browser.setStyleSheet(ModernStyle.document_style(ThemeManager.colors()))
        self.browser.setHtml(document_div(content))
        frame_layout.addWidget(self.browser)
        self.layout.addWidget(frame, 1)

        self.button_row = QHBoxLayout()
        self.button_row.setSpacing(8)
        self.layout.addLayout(self.button_row)
        self.button_row.addStretch(1)

        for text, url in links or []:
            self.add_link_button(text, url)
        self.add_close_button()

    def add_link_button(self, text: str, url: str) -> QPushButton:
        from .widgets import make_button

        button = make_button(text, "default", parent=self, min_width=110)
        button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(url)))
        self.button_row.addWidget(button)
        return button

    def add_close_button(self) -> QPushButton:
        from .widgets import make_button

        button = make_button("Close", "primary", parent=self, min_width=110)
        button.setDefault(True)
        button.clicked.connect(self.accept)
        self.button_row.addWidget(button)
        return button
