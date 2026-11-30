"""Small proxy style for the few metrics QSS cannot express.

Keeps the stylesheet in charge of colour and shape; this only nudges native metrics (overlay
scrollbars, splitter width, scrollbar extent) and leaves the rest to the platform style.
"""

from __future__ import annotations

from PySide6.QtWidgets import QProxyStyle, QStyle


class OpenPiStyle(QProxyStyle):
    def styleHint(self, hint, option=None, widget=None, returnData=None) -> int:
        if hint == QStyle.StyleHint.SH_ScrollBar_Transient:
            return 1
        return super().styleHint(hint, option, widget, returnData)

    def pixelMetric(self, metric, option=None, widget=None) -> int:
        if metric == QStyle.PixelMetric.PM_ScrollBarExtent:
            return 12
        if metric == QStyle.PixelMetric.PM_SplitterWidth:
            return 6
        return super().pixelMetric(metric, option, widget)
