"""Apply the design tokens: one stylesheet, one palette, zoom-safe.

All values live in `tokens.py`. This module keeps the small stable API the rest of the UI uses
(`apply`, `apply_zoom`) and the module-level colour aliases (`theme.ACCENT`, …) that custom
widgets read.
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from . import tokens as _tokens
from .tokens import DARK, LIGHT, MONO, Palette, palette, resolve_mode  # noqa: F401 (re-export)

# Module-level aliases, refreshed by apply(); widget code reads these directly.
BG = DARK.bg
PANEL = DARK.surface
PANEL_2 = DARK.surface2
LINE = DARK.border
TEXT = DARK.text
DIM = DARK.muted
ACCENT = DARK.accent
OK = DARK.success
WARN = DARK.warning
ERR = DARK.danger
CODE_BG = DARK.code_bg
CODE_FG = DARK.code_fg

_current_mode = "dark"
_current_zoom = 0


def apply(app: QApplication, mode: str = "dark", zoom: int = 0) -> None:
    global _current_mode, _current_zoom
    global BG, PANEL, PANEL_2, LINE, TEXT, DIM, ACCENT, OK, WARN, ERR, CODE_BG, CODE_FG
    _current_mode, _current_zoom = mode, zoom
    t = _tokens.tokens(mode, zoom)
    p = t.p
    (BG, PANEL, PANEL_2, LINE, TEXT, DIM, ACCENT, OK, WARN, ERR, CODE_BG, CODE_FG) = (
        p.bg, p.surface, p.surface2, p.border, p.text, p.muted, p.accent,
        p.success, p.warning, p.danger, p.code_bg, p.code_fg)

    app.setStyleSheet(_tokens.qss(t))
    app_palette = app.palette()
    app_palette.setColor(QPalette.ColorRole.Window, QColor(p.bg))
    app_palette.setColor(QPalette.ColorRole.Base, QColor(p.surface))
    app_palette.setColor(QPalette.ColorRole.Text, QColor(p.text))
    app_palette.setColor(QPalette.ColorRole.WindowText, QColor(p.text))
    app_palette.setColor(QPalette.ColorRole.Highlight, QColor(p.accent_soft))
    app_palette.setColor(QPalette.ColorRole.HighlightedText, QColor(p.text_strong))
    app_palette.setColor(QPalette.ColorRole.Accent, QColor(p.accent))
    app.setPalette(app_palette)


def apply_zoom(app: QApplication, level: int) -> None:
    """Zoom multiplies fonts *and* spacing/radius by rebuilding the sheet at the new level."""
    apply(app, _current_mode, level)
