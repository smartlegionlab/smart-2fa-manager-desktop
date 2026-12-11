# ==============================================================
# Smart 2FA Manager (Gui)
# https://github.com/smartlegionlab/smart-2fa-manager-desktop
# Copyright (c) 2026, Alexander Suvorov. All rights reserved.
# License: BSD 3-Clause
# ==============================================================
from pathlib import Path
from typing import Optional

from PyQt5.QtCore import QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap

ICON_SIZES = (16, 22, 24, 32, 48, 64, 96, 128, 256)

TILE_COLOR = "#000000"
LOCK_COLOR = "#2a8f5e"
CODE_COLOR = "#ffffff"
CODE_FONT = "DejaVu Sans Mono, Consolas, monospace"
CODE_TEXT = "010101"

_cache: Optional[QIcon] = None


def render(size: int) -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)

    radius = size * 0.22
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(TILE_COLOR))
    painter.drawRoundedRect(QRectF(0.0, 0.0, float(size), float(size)), radius, radius)

    body_width = size * 0.52
    body_height = size * 0.38
    body_left = (size - body_width) / 2.0
    body_top = size * 0.42
    body_radius = size * 0.06
    painter.setBrush(QColor(LOCK_COLOR))
    painter.drawRoundedRect(
        QRectF(body_left, body_top, body_width, body_height), body_radius, body_radius
    )

    shackle_pen = QPen(QColor(LOCK_COLOR))
    shackle_pen.setWidthF(max(1.4, size * 0.085))
    shackle_pen.setCapStyle(Qt.FlatCap)
    shackle_pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(shackle_pen)
    painter.setBrush(Qt.NoBrush)
    shackle_width = body_width * 0.62
    shackle_left = (size - shackle_width) / 2.0
    shackle_top = body_top - size * 0.26
    shackle_rect = QRectF(
        shackle_left, shackle_top, shackle_width, size * 0.34
    )
    painter.drawArc(shackle_rect, 0, 180 * 16)
    painter.drawLine(
        int(shackle_left), int(shackle_top + shackle_rect.height() / 2.0),
        int(shackle_left), int(body_top)
    )
    painter.drawLine(
        int(shackle_left + shackle_width), int(shackle_top + shackle_rect.height() / 2.0),
        int(shackle_left + shackle_width), int(body_top)
    )

    font = QFont("DejaVu Sans Mono")
    font.setStyleHint(QFont.Monospace)
    font.setBold(True)
    font.setPixelSize(max(3, int(body_height * 0.30)))
    font.setLetterSpacing(QFont.PercentageSpacing, 90)
    painter.setFont(font)
    painter.setPen(QColor(CODE_COLOR))
    painter.drawText(
        QRectF(body_left, body_top, body_width, body_height),
        int(Qt.AlignCenter),
        CODE_TEXT,
    )

    painter.end()
    return pixmap


def app_icon() -> QIcon:
    global _cache
    if _cache is None:
        icon = QIcon()
        for size in ICON_SIZES:
            icon.addPixmap(render(size))
        _cache = icon
    return _cache


def write_icon_file(path: Path, size: int = 512) -> bool:
    target = Path(path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        pixmap = render(size)
        return bool(pixmap.save(str(target), "PNG"))
    except (OSError, RuntimeError):
        return False
