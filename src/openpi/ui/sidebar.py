"""Project → session sidebar: QTreeView + model + delegate.

Rows are single-line with a painted status dot (live/busy/idle), so a project's sessions read at
a glance without a second text line. The delegate paints sessions; project rows use the default
style. Selection/hover come from the QSS `QTreeView::item` rules.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QModelIndex, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPalette, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTreeView,
)

from . import theme
from .icons import themed

ROLE_KIND = int(Qt.ItemDataRole.UserRole) + 1
ROLE_VALUE = int(Qt.ItemDataRole.UserRole) + 2
ROLE_STATE = int(Qt.ItemDataRole.UserRole) + 3


class _Delegate(QStyledItemDelegate):
    def paint(self, painter, option, index: QModelIndex) -> None:
        if index.data(ROLE_KIND) != "session":
            super().paint(painter, option, index)
            return
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.text = ""
        style = opt.widget.style() if opt.widget is not None else QApplication.style()
        style.drawPrimitive(QStyle.PrimitiveElement.PE_PanelItemViewItem, opt, painter, opt.widget)

        state = index.data(ROLE_STATE) or "idle"
        color = {"live": theme.OK, "busy": theme.OK, "wait": theme.WARN}.get(state, theme.LINE)
        rect = option.rect
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(color))
        painter.setPen(Qt.PenStyle.NoPen)
        cy = rect.center().y()
        painter.drawEllipse(rect.left() + 12, cy - 3, 7, 7)
        text_color = option.palette.color(QPalette.ColorRole.Text)
        painter.setPen(QColor(text_color))
        painter.drawText(rect.adjusted(28, 0, -8, 0),
                         int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                         index.data(Qt.ItemDataRole.DisplayRole) or "")
        painter.restore()

    def sizeHint(self, option, index: QModelIndex) -> QSize:
        base = super().sizeHint(option, index)
        return QSize(base.width(), max(base.height(), 32))


class Sidebar(QTreeView):
    project_clicked = Signal(str)
    session_clicked = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._model = QStandardItemModel(self)
        self.setModel(self._model)
        self.setHeaderHidden(True)
        self.setRootIsDecorated(True)
        self.setIndentation(12)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setUniformRowHeights(True)
        self.setItemDelegate(_Delegate(self))
        self.clicked.connect(self._clicked)

    def set_rows(self, rows: list[dict], projects: list[str], current_project: str,
                 live_keys: set[str]) -> None:
        self._model.clear()
        root = self._model.invisibleRootItem()
        for cwd in projects:
            project = QStandardItem(Path(cwd).name if cwd else "(no folder)")
            project.setIcon(themed("folder"))
            project.setData("project", ROLE_KIND)
            project.setData(cwd, ROLE_VALUE)
            project.setEditable(False)
            project.setToolTip(cwd)
            for row in [r for r in rows if r["cwd"] == cwd]:
                item = QStandardItem(row["title"][:48])
                item.setData("session", ROLE_KIND)
                item.setData(row["key"], ROLE_VALUE)
                state = "live" if (row["key"] in live_keys or row["busy"]) else "idle"
                item.setData(state, ROLE_STATE)
                item.setEditable(False)
                item.setToolTip(f"{row['cwd']}\n{row['preview'] or row['id']}")
                project.appendRow(item)
            root.appendRow(project)
            index = project.index()
            self.setExpanded(index, cwd == current_project)

    def _clicked(self, index: QModelIndex) -> None:
        kind = index.data(ROLE_KIND)
        value = index.data(ROLE_VALUE)
        if kind == "project":
            self.project_clicked.emit(value or "")
        elif kind == "session":
            self.session_clicked.emit(value or "")
