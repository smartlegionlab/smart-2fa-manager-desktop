# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
import html
import re
from typing import List, Optional, Tuple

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

BODY_SIZE = 12
LINE_GAP = 8
HEADING_GAP_TOP = 18
HEADING_GAP_BOTTOM = 8
TABLE_CELL_PAD = 6
LIST_MARKER_WIDTH = 20


def document_div(body: str) -> str:
    return (
        f'<div style="font-family: {ModernStyle.FONT_FAMILY};'
        f' font-size: {BODY_SIZE}px;">{body}</div>'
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
                f' font-family: {ModernStyle.MONOSPACE_FAMILY};">{snippet}</span>'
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
        self._lines = [line.rstrip() for line in text.splitlines()]

    def to_html(self) -> str:
        colors = ThemeManager.colors()
        blocks: List[str] = []
        index = 0
        total = len(self._lines)
        while index < total:
            line = self._lines[index].strip()
            if not line:
                index += 1
                continue
            if line.startswith("|"):
                rows, index = self._collect_table(index)
                blocks.append(self._table(rows))
                continue
            if line.startswith("#"):
                level = len(line) - len(line.lstrip("#"))
                blocks.append(self._heading(level, line[level:].strip()))
                index += 1
                continue
            if line.startswith("- "):
                items, index = self._collect_list(index)
                blocks.append(self._list(items))
                continue
            paragraph, index = self._collect_paragraph(index)
            blocks.append(self._paragraph(paragraph))
        return f'<div style="color: {colors["fg_light"]};">{"".join(blocks)}</div>'

    def _collect_table(self, index: int) -> Tuple[List[List[str]], int]:
        rows: List[List[str]] = []
        total = len(self._lines)
        while index < total and self._lines[index].strip().startswith("|"):
            raw = self._lines[index].strip().strip("|")
            cells = [cell.strip() for cell in raw.split("|")]
            if not (cells and all(cell and set(cell) <= set("-: ") for cell in cells)):
                rows.append(cells)
            index += 1
        return rows, index

    def _collect_list(self, index: int) -> Tuple[List[str], int]:
        items: List[str] = []
        total = len(self._lines)
        while index < total:
            line = self._lines[index].strip()
            if line.startswith("- "):
                items.append(line[2:].strip())
            elif line and items and not line.startswith(("#", "|")):
                items[-1] = f"{items[-1]} {line}"
            else:
                break
            index += 1
        return items, index

    def _collect_paragraph(self, index: int) -> Tuple[str, int]:
        chunks: List[str] = []
        total = len(self._lines)
        while index < total:
            line = self._lines[index].strip()
            if not line or line.startswith(("#", "|", "- ")):
                break
            chunks.append(line)
            index += 1
        return " ".join(chunks), index

    @staticmethod
    def _heading(level: int, title: str) -> str:
        colors = ThemeManager.colors()
        if level <= 2:
            color = colors["selection"]
            size = 17 if level == 1 else 14
        else:
            color = colors["accent_green"]
            size = 13
        return (
            f'<p style="color: {color}; font-size: {size}px; font-weight: bold;'
            f' margin-top: {HEADING_GAP_TOP}px; margin-bottom: {HEADING_GAP_BOTTOM}px;'
            f' margin-left: 0; margin-right: 0;">{inline_html(title)}</p>'
        )

    @staticmethod
    def _paragraph(text: str) -> str:
        colors = ThemeManager.colors()
        return (
            f'<p style="color: {colors["fg_light"]}; font-size: {BODY_SIZE}px;'
            f' margin-top: 0; margin-bottom: {LINE_GAP}px; margin-left: 0;'
            f' margin-right: 0;">{inline_html(text)}</p>'
        )

    @staticmethod
    def _list(items: List[str]) -> str:
        colors = ThemeManager.colors()
        rows = []
        for item in items:
            rows.append(
                "<tr>"
                f'<td width="{LIST_MARKER_WIDTH}" valign="top"'
                f' style="color: {colors["accent_green"]};'
                f' font-size: {BODY_SIZE + 2}px; padding-top: 0px;'
                f' padding-bottom: 4px;">&#8226;</td>'
                f'<td valign="top" style="color: {colors["fg_light"]};'
                f' font-size: {BODY_SIZE}px; padding-bottom: 4px;">{inline_html(item)}</td>'
                "</tr>"
            )
        return (
            '<table cellspacing="0" cellpadding="0" width="100%"'
            f' style="margin-top: 0; margin-bottom: {LINE_GAP}px;">'
            + "".join(rows)
            + "</table>"
        )

    @staticmethod
    def _table(rows: List[List[str]]) -> str:
        if not rows:
            return ""
        colors = ThemeManager.colors()
        head_cells = rows[0]
        widths = MarkdownDocument._column_widths(rows)
        head = "".join(
            f'<td width="{widths[position]}%" valign="top"'
            f' style="color: {colors["fg_medium"]}; font-size: {BODY_SIZE - 1}px;'
            f' font-weight: bold; padding: 5px {TABLE_CELL_PAD}px;">{inline_html(cell)}</td>'
            for position, cell in enumerate(head_cells)
        )
        body = ""
        for row in rows[1:]:
            cells = "".join(
                f'<td valign="top" style="color: {colors["fg_light"]};'
                f' font-size: {BODY_SIZE}px; padding: {TABLE_CELL_PAD}px;'
                f' border-top: 1px solid {colors["border"]};">'
                f"{inline_html(cell)}</td>"
                for cell in row
            )
            body += f"<tr>{cells}</tr>"
        return (
            '<table cellspacing="0" cellpadding="0" width="100%"'
            f' style="margin-top: 0; margin-bottom: {LINE_GAP}px;">'
            f'<tr style="background-color: {colors["bg_light"]};">{head}</tr>'
            f"{body}</table>"
        )

    @staticmethod
    def _column_widths(rows: List[List[str]]) -> List[int]:
        columns = max(len(row) for row in rows)
        lengths = [0] * columns
        for row in rows:
            for position, cell in enumerate(row):
                lengths[position] = max(lengths[position], len(cell))
        total = sum(lengths) or 1
        percents = [max(12, int(length * 100 / total)) for length in lengths]
        scale = 100.0 / sum(percents)
        return [int(percent * scale) for percent in percents]


class DocumentDialog(QDialog):

    def __init__(self, title: str, content: str,
                 links: Optional[List[Tuple[str, str]]] = None,
                 parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(760, 560)
        self.resize(820, 660)

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(16, 16, 16, 16)
        self.layout.setSpacing(12)

        frame = QFrame()
        frame.setObjectName("card")
        frame_layout = QVBoxLayout(frame)
        frame_layout.setContentsMargins(20, 18, 20, 18)

        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(True)
        self.browser.setStyleSheet(ModernStyle.document_style(ThemeManager.colors()))
        self.browser.document().setDocumentMargin(0)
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


def section_heading(text: str, level: int = 2) -> str:
    return MarkdownDocument._heading(level, text)


def bullet_list(items: List[str]) -> str:
    return MarkdownDocument._list(items)


def definition_table(pairs: List[Tuple[str, str]], label_width: int = 34,
                     raw_values: bool = False) -> str:
    colors = ThemeManager.colors()
    rows = []
    for position, (label, value) in enumerate(pairs):
        border = "" if position == 0 else f" border-top: 1px solid {colors['border']};"
        rendered = value if raw_values else inline_html(value)
        rows.append(
            "<tr>"
            f'<td width="{label_width}%" valign="top"'
            f' style="color: {colors["fg_medium"]}; font-size: {BODY_SIZE}px;'
            f' padding: {TABLE_CELL_PAD}px 8px {TABLE_CELL_PAD}px 0;{border}">'
            f"{inline_html(label)}</td>"
            f'<td valign="top" style="color: {colors["fg_light"]};'
            f' font-size: {BODY_SIZE}px; padding: {TABLE_CELL_PAD}px 0;{border}">'
            f"{rendered}</td>"
            "</tr>"
        )
    return (
        '<table cellspacing="0" cellpadding="0" width="100%"'
        f' style="margin-top: 0; margin-bottom: {LINE_GAP}px;">'
        + "".join(rows)
        + "</table>"
    )
