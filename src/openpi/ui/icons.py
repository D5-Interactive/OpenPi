"""Lucide icons, recoloured per theme and cached.

Lucide (ISC, see `icons/LICENSE`) ships `stroke="currentColor"`; we substitute the colour and
render the SVG at the device pixel ratio, so icons stay sharp on HiDPI and follow light/dark.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

ICON_DIR = Path(__file__).with_name("icons")


def _dpr() -> float:
    screen = QGuiApplication.primaryScreen()
    return float(screen.devicePixelRatio()) if screen is not None else 1.0


@lru_cache(maxsize=512)
def _render(name: str, color: str, size: int, dpr: float) -> QPixmap:
    try:
        svg = (ICON_DIR / f"{name}.svg").read_text()
    except OSError:
        return QPixmap()
    renderer = QSvgRenderer(QByteArray(svg.replace("currentColor", color).encode()))
    pixels = max(1, round(size * dpr))
    pixmap = QPixmap(pixels, pixels)
    pixmap.fill(Qt.GlobalColor.transparent)
    pixmap.setDevicePixelRatio(dpr)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return pixmap


def icon(name: str, color: str, size: int = 18) -> QIcon:
    return QIcon(_render(name, color, size, _dpr()))


def themed(name: str, role: str = "muted", size: int = 18) -> QIcon:
    from . import theme

    color = {"muted": theme.DIM, "text": theme.TEXT, "accent": theme.ACCENT,
             "ok": theme.OK, "warn": theme.WARN, "danger": theme.ERR}.get(role, theme.DIM)
    return icon(name, color, size)
