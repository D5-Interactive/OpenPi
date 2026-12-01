"""Motion: short fades that respect the system's reduced-motion preference.

`reduced_motion()` reads `QStyleHints.accessibility().motionPreference()` (Qt 6.12). Keep the
styleHints reference alive while reading it — the hints object is owned by the style.
"""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt
from PySide6.QtWidgets import QApplication, QWidget

DURATION = 150
EASING = QEasingCurve.Type.OutCubic


def reduced_motion() -> bool:
    app = QApplication.instance()
    if app is None:
        return False
    hints = app.styleHints()
    try:
        return hints.accessibility().motionPreference() == Qt.MotionPreference.ReducedMotion
    except (AttributeError, RuntimeError):
        return False


def fade_in(widget: QWidget, duration: int = DURATION) -> None:
    """Fade a top-level widget (popup/menu) in; a no-op under reduced motion."""
    if reduced_motion():
        widget.setWindowOpacity(1.0)
        return
    widget.setWindowOpacity(0.0)
    animation = QPropertyAnimation(widget, b"windowOpacity", widget)
    animation.setDuration(duration)
    animation.setStartValue(0.0)
    animation.setEndValue(1.0)
    animation.setEasingCurve(EASING)
    animation.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)
