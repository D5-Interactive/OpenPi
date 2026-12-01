"""One session's whole surface: header controls, transcript, composer, context footer."""

from __future__ import annotations

from PySide6.QtCore import QSize, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .composer import Composer
from .icons import themed
from .dialogs import handle_ui_request
from .model_selector import ModelSelector
from .transcript import TranscriptView


def fmt_tokens(count: int | None) -> str:
    if not count:
        return "0"
    if count >= 1000:
        return f"{count / 1000:.0f}k"
    return str(count)


class SessionPane(QWidget):
    close_requested = Signal()
    status = Signal(str)
    settings_changed = Signal()

    def __init__(self, session, settings=None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.session = session
        self.settings = settings
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(14, 8, 14, 6)
        header.setSpacing(8)
        self.name = QLabel()
        self.name.setObjectName("title")
        self.rename_button = QPushButton()
        self.rename_button.setIcon(themed("pencil"))
        self.rename_button.setIconSize(QSize(16, 16))
        self.rename_button.setFixedWidth(28)
        self.rename_button.setToolTip("Rename session")
        self.rename_button.clicked.connect(self._rename)
        self.model = ModelSelector()
        self.model.setToolTip("Model")
        self.model.model_chosen.connect(self._model_chosen)
        self.thinking = QComboBox()
        self.thinking.setToolTip("Thinking level")
        self.thinking.activated.connect(self._thinking_chosen)
        self.state_label = QLabel()
        self.state_label.setObjectName("muted")
        close = QPushButton()
        close.setIcon(themed("x"))
        close.setIconSize(QSize(16, 16))
        close.setFixedWidth(28)
        close.setToolTip("Close session (pi keeps the transcript on disk)")
        close.clicked.connect(self.close_requested)
        header.addWidget(self.name)
        header.addWidget(self.rename_button)
        header.addWidget(self.model)
        header.addWidget(self.thinking)
        header.addWidget(self.state_label, 1)
        header.addWidget(close)
        layout.addLayout(header)

        self.transcript = TranscriptView()
        layout.addWidget(self.transcript, 1)

        self.composer = Composer()
        self.composer.set_commands(session.commands)
        from openpi.pi.agents import discover

        self.agents = discover(getattr(session, "cwd", None))
        favorites = list(settings.favorite_agents) if settings else []
        current = getattr(session, "agent_path", "") or ""
        self.composer.set_agents(self.agents, current, favorites)
        self.composer.agent.setVisible(hasattr(session, "set_agent"))
        self.composer.agent_chosen.connect(self._agent_chosen)
        self.composer.agent_favorite.connect(self._agent_favorite)
        composer_wrap = QWidget()
        wrap_layout = QVBoxLayout(composer_wrap)
        wrap_layout.setContentsMargins(16, 6, 16, 12)
        wrap_layout.addWidget(self.composer)
        layout.addWidget(composer_wrap)

        footer = QHBoxLayout()
        footer.setContentsMargins(14, 0, 14, 8)
        footer.setSpacing(10)
        self.context_bar = QProgressBar()
        self.context_bar.setFixedWidth(120)
        self.context_bar.setRange(0, 100)
        self.context_bar.setTextVisible(False)
        self.context = QLabel()
        self.context.setObjectName("stats")
        self.cost = QLabel()
        self.cost.setObjectName("stats")
        self.cwd = QLabel(session.cwd or "")
        self.cwd.setObjectName("stats")
        footer.addWidget(QLabel("context"))
        footer.addWidget(self.context_bar)
        footer.addWidget(self.context)
        footer.addWidget(self.cost)
        footer.addStretch(1)
        footer.addWidget(self.cwd)
        layout.addLayout(footer)

        self.composer.submitted.connect(self._send)
        self.composer.abort_requested.connect(self._abort)
        session.changed.connect(self._refresh)
        session.state_changed.connect(self._refresh_state)
        session.ui_request.connect(lambda request: handle_ui_request(request, session, self))
        session.notify.connect(self._notify)
        session.failed.connect(self._failed)

        self._refresh()
        self._refresh_state()

    # -- actions ---------------------------------------------------------

    def _send(self, text: str, images=None) -> None:
        if self.session.transcript.busy:
            self.session.steer(text)
        else:
            self.session.prompt(text, images=images)

    def _abort(self) -> None:
        self.session.clear_queue()
        self.session.abort()

    def _rename(self) -> None:
        current = self.session.state.session_name or ""
        name, ok = QInputDialog.getText(self, "Rename session", "Name:", text=current)
        if ok and name.strip():
            self.session.rename(name.strip())

    def _model_chosen(self, provider: str, model_id: str) -> None:
        self.session.set_model(provider, model_id)

    def apply_favorites(self, providers: list[str], models: list[str]) -> None:
        self.model.set_favorites(providers, models)

    def apply_agent_favorites(self, favorites: list[str]) -> None:
        self.composer.agent.set_favorites(favorites)

    def _agent_chosen(self, path: str) -> None:
        if not hasattr(self.session, "set_agent"):
            self.status.emit("agents are set on the server for remote sessions")
            return
        if not self.session.set_agent(path or None):
            self.status.emit("wait for the session to go idle before switching agents")
            return
        if self.settings is not None:
            self.settings.last_agent = path
        self.settings_changed.emit()
        self.status.emit(f"agent: {self.composer.agent.text()}")

    def _agent_favorite(self, name: str) -> None:
        if self.settings is None:
            return
        if name in self.settings.favorite_agents:
            self.settings.favorite_agents.remove(name)
        else:
            self.settings.favorite_agents.append(name)
        self.settings_changed.emit()

    def _thinking_chosen(self, index: int) -> None:
        level = self.thinking.itemText(index)
        if level:
            self.session.set_thinking(level)

    # -- rendering -------------------------------------------------------

    def _refresh(self) -> None:
        self.transcript.render(self.session.transcript)
        self.composer.set_busy(self.session.transcript.busy)
        steering, follow_up = self.session.transcript.queued
        self.composer.set_queue(steering, follow_up)
        self.state_label.setText("working" if self.session.transcript.busy else "")

    def _refresh_state(self) -> None:
        state = self.session.state
        self.name.setText(state.session_name or "new session")
        self.cwd.setText(self.session.cwd or "")

        signature = (len(self.session.models), self.session.models[0].id if self.session.models else "")
        if self.session.models and signature != getattr(self, "_model_sig", None):
            self._model_sig = signature
            provider = state.model.provider if state.model else ""
            model_id = state.model.id if state.model else ""
            self.model.set_models(self.session.models, provider, model_id)

        levels = list(self.session.levels) or ["off", "minimal", "low", "medium", "high"]
        if state.thinking_level not in levels:
            levels = [*levels, state.thinking_level]
        if getattr(self, "_level_sig", None) != levels:
            self._level_sig = levels
            self.thinking.blockSignals(True)
            self.thinking.clear()
            self.thinking.addItems(levels)
            self.thinking.blockSignals(False)
        if self.thinking.currentText() != state.thinking_level:
            self.thinking.setCurrentText(state.thinking_level)

        stats = self.session.stats
        if stats and stats.context_usage:
            usage = stats.context_usage
            percent = int(usage.percent or 0)
            self.context_bar.setValue(percent)
            state = "ok" if percent < 60 else "warn" if percent < 85 else "error"
            self.context_bar.setProperty("state", state)
            self.context_bar.style().unpolish(self.context_bar)
            self.context_bar.style().polish(self.context_bar)
            self.context.setText(f"{fmt_tokens(usage.tokens)} / {fmt_tokens(usage.contextWindow)}"
                                 f" · {percent}%")
            self.cost.setText(f"${stats.cost:.2f}")
        elif stats:
            self.cost.setText(f"${stats.cost:.2f}")

    def _notify(self, message: str, kind: str) -> None:
        if kind == "editor":
            self.composer.set_text(message)
            return
        prefix = {"warning": "⚠ ", "error": "✕ "}.get(kind, "")
        self.status.emit(prefix + message)

    def _failed(self, message: str) -> None:
        self.status.emit(f"pi: {message}")
