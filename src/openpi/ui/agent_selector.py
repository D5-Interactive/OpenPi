"""Agent picker: searchable popup with FAVORITES and AGENTS groups.

Mirrors OpenChamber's agent menu: pinned agents first, a check for the current one, a star that
toggles a favourite, and Tab to walk the list. pi has no agent registry, so an "agent" is a
markdown file that is appended to the system prompt (see `pi/agents.py`).
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from openpi.pi.agents import Agent

from . import motion


class _Popup(QWidget):
    def __init__(self, selector: "AgentSelector") -> None:
        super().__init__(selector, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search agents")
        self.search.textChanged.connect(self._filter)
        layout.addWidget(self.search)

        hint = QHBoxLayout()
        legend = QLabel("FAVORITES")
        legend.setObjectName("muted")
        hint.addWidget(legend)
        hint.addStretch(1)
        cycle = QLabel("Tab to cycle")
        cycle.setObjectName("muted")
        hint.addWidget(cycle)
        layout.addLayout(hint)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setColumnCount(2)
        self.tree.setIndentation(10)
        self.tree.setRootIsDecorated(False)
        self.tree.setMaximumWidth(360)
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(0, self.tree.header().ResizeMode.Stretch)
        self.tree.header().setSectionResizeMode(1, self.tree.header().ResizeMode.ResizeToContents)
        layout.addWidget(self.tree)
        self.setMinimumWidth(300)
        self._groups: list[QTreeWidgetItem] = []

    def populate(self, agents: list[Agent], current_path: str, favorites: list[str]) -> None:
        self.tree.clear()
        self._groups = []
        favs = [a for a in agents if a.name in favorites]
        rest = [a for a in agents if a.name not in favorites]
        if favs:
            self._group("FAVORITES", favs, current_path)
        self._group("AGENTS", rest, current_path)
        if not agents:
            self._group("AGENTS", [], current_path)

    def _group(self, title: str, agents: list[Agent], current_path: str) -> None:
        group = QTreeWidgetItem(self.tree)
        group.setText(0, title)
        group.setFlags(Qt.ItemFlag.NoItemFlags)
        group.setFirstColumnSpanned(True)
        group.setData(0, Qt.ItemDataRole.UserRole, None)
        self._groups.append(group)
        for agent in agents:
            child = QTreeWidgetItem(group)
            mark = "✓  " if agent.path == current_path else "     "
            bullet = "•"
            child.setText(0, f"{mark}{bullet}  {agent.name}")
            child.setText(1, "★")
            child.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            child.setData(0, Qt.ItemDataRole.UserRole, ("agent", agent.path, agent.name))
            child.setToolTip(0, agent.description or agent.path)
            group.setExpanded(True)

    def _filter(self, text: str) -> None:
        needle = text.lower()
        for group in self._groups:
            shown = 0
            for i in range(group.childCount()):
                child = group.child(i)
                match = needle in child.text(0).lower() or needle in (child.toolTip(0) or "").lower()
                child.setHidden(not match)
                shown += int(match)
            group.setHidden(shown == 0 and group.text(0) != "AGENTS")

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Tab, Qt.Key.Key_Down):
            tree = self.tree
            current = tree.currentItem()
            items = [group.child(i) for group in self._groups for i in range(group.childCount())
                     if not group.child(i).isHidden()]
            if items:
                index = items.index(current) + 1 if current in items else 0
                tree.setCurrentItem(items[index % len(items)])
                tree.scrollToItem(items[index % len(items)])
            event.accept()
            return
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
            return
        super().keyPressEvent(event)


class AgentSelector(QPushButton):
    agent_chosen = Signal(str)      # file path ("" for the default agent)
    favorite_toggled = Signal(str)  # agent name

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMaximumWidth(180)
        self.setMinimumWidth(110)
        self.setText("default")
        self._agents: list[Agent] = []
        self._favorites: list[str] = []
        self._current = ""
        self._popup = _Popup(self)
        self._popup.tree.itemClicked.connect(self._clicked)
        self.clicked.connect(self._toggle)

    def set_agents(self, agents: list[Agent], current_path: str, favorites: list[str]) -> None:
        self._agents = agents
        self._favorites = list(favorites)
        self._current = current_path or ""
        self._refresh_label()

    def set_favorites(self, favorites: list[str]) -> None:
        self._favorites = list(favorites)

    def _refresh_label(self) -> None:
        match = next((a for a in self._agents if a.path == self._current), None)
        self.setText(match.name if match else "default")
        self.setToolTip(match.description if match else "default agent (pi's system prompt)")

    def _toggle(self) -> None:
        self._popup.populate(self._agents, self._current, self._favorites)
        self._popup.search.clear()
        point = self.mapToGlobal(self.rect().topLeft())
        self._popup.adjustSize()
        self._popup.resize(max(300, self.width() + 160), min(self._popup.height(), 420))
        self._popup.move(point.x(), point.y() - self._popup.height())
        self._popup.show()
        motion.fade_in(self._popup)
        self._popup.search.setFocus()

    def _clicked(self, item: QTreeWidgetItem, column: int) -> None:
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not data:
            return
        _kind, path, name = data
        if column == 1:
            if name in self._favorites:
                self._favorites.remove(name)
            else:
                self._favorites.append(name)
            self.favorite_toggled.emit(name)
            item.setText(1, "★" if name in self._favorites else "☆")
            return
        self._current = path
        self._refresh_label()
        self._popup.hide()
        self.agent_chosen.emit(path)
