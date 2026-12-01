from openpi.protocol.records import State
from openpi.pi.transcript import Transcript
from openpi.ui.composer import Composer
from openpi.ui.markdown import render_markdown
from openpi.ui.transcript import TranscriptView
from openpi.ui.window import MainWindow


def test_markdown_renders_formatting_and_code():
    html = render_markdown("**bold** and `x = 1`\n\n```python\nprint(1)\n```")
    assert "<strong>bold</strong>" in html
    assert "<code" in html
    assert "print(1)" in html


def test_markdown_escapes_raw_html():
    html = render_markdown("<script>alert(1)</script>")
    assert "<script>" not in html


def test_transcript_view_renders_blocks_and_updates_text(app):
    t = Transcript()
    t.apply({"type": "message_start", "message": {"role": "user", "content": "hello", "timestamp": 1}})
    t.apply({"type": "message_start",
             "message": {"role": "assistant", "content": [], "stopReason": "pending", "timestamp": 2}})
    t.apply({"type": "message_update",
             "assistantMessageEvent": {"type": "text_delta", "contentIndex": 0, "delta": "answer"}})
    view = TranscriptView()
    view.render(t)
    assert view.block_count() == 2
    labels = view.visible_text()
    assert "hello" in labels and "answer" in labels

    t.apply({"type": "message_update",
             "assistantMessageEvent": {"type": "text_delta", "contentIndex": 0, "delta": " more"}})
    view.render(t)
    assert view.block_count() == 2
    assert "answer more" in view.visible_text()


def test_composer_emits_prompt_on_ctrl_enter(app):
    sent = []
    composer = Composer()
    composer.submitted.connect(lambda message, images: sent.append((message, images)))
    composer.set_text("do the thing")
    composer.submit()
    assert sent == [("do the thing", [])]
    assert composer.text() == ""


def test_slash_autocomplete_pops_up_matches(app):
    from types import SimpleNamespace

    composer = Composer()
    composer.set_commands([SimpleNamespace(name="skill:plan", description=""),
                           SimpleNamespace(name="skill:triage", description="")])
    composer.set_text("/ski")
    composer._maybe_autocomplete()
    assert composer.popup.count() == 2
    composer.popup.hide()


def test_main_window_constructs_without_sessions(app, tmp_path):
    window = MainWindow(session_root=tmp_path, state_dir=tmp_path)
    assert window.session_count() == 0
    window.close()
    window.deleteLater()
    app.processEvents()


def test_model_selector_groups_and_pins_favorites(app):
    from openpi.protocol.records import Model
    from openpi.ui.model_selector import ModelSelector

    selector = ModelSelector()
    models = [Model(id="a", provider="p1", name="A"),
              Model(id="b", provider="p2", name="B"),
              Model(id="c", provider="p1", name="C")]
    selector.set_models(models, "p1", "a")
    selector.set_favorites(["p2"], ["p1/c"])
    selector._toggle()
    tree = selector._popup.tree
    groups = [tree.topLevelItem(i).text(0) for i in range(tree.topLevelItemCount())]
    assert groups[0].startswith("★ p2")
    first_p1_child = tree.topLevelItem(1).child(0).text(0)
    assert first_p1_child.startswith("★ C")
    selector._popup.hide()
    selector.deleteLater()
    app.processEvents()


def test_settings_dialog_round_trips_theme_and_zoom(app):
    from openpi import config
    from openpi.ui.settings import SettingsDialog

    settings = config.Settings(theme="dark", zoom=0)
    dialog = SettingsDialog(settings, {"p": ["m1", "m2"]})
    assert dialog.theme.currentText() == "dark"
    dialog.theme.setCurrentText("light")
    dialog.zoom.setValue(2)
    dialog.accept()
    assert settings.theme == "light"
    assert settings.zoom == 2
    dialog.deleteLater()
    app.processEvents()


def test_agent_selector_groups_favorites_and_marks_current(app):
    from openpi.pi.agents import Agent
    from openpi.ui.agent_selector import AgentSelector

    selector = AgentSelector()
    agents = [Agent("Build", "/a/build.md"), Agent("Plan", "/a/plan.md"),
              Agent("d5-dog", "/a/dog.md")]
    selector.set_agents(agents, "/a/build.md", ["Plan"])
    selector._toggle()
    tree = selector._popup.tree
    assert tree.topLevelItem(0).text(0) == "FAVORITES"
    assert "Plan" in tree.topLevelItem(0).child(0).text(0)
    assert tree.topLevelItem(0).child(0).text(1) == "★"
    current = tree.topLevelItem(1).child(0).text(0)
    assert "✓" in current and "Build" in current
    selector._popup.hide()
    selector.deleteLater()
    app.processEvents()


def test_sidebar_builds_project_and_session_rows(app):
    from openpi.ui.sidebar import Sidebar

    sidebar = Sidebar()
    rows = [{"key": "s1", "title": "one", "cwd": "/p", "path": "p1", "preview": "",
             "id": "s1", "busy": False}]
    sidebar.set_rows(rows, ["/p"], "/p", {"s1"})
    model = sidebar.model()
    assert model.rowCount() == 1
    project = model.index(0, 0)
    assert model.rowCount(project) == 1
    emitted = []
    sidebar.session_clicked.connect(emitted.append)
    sidebar._clicked(model.index(0, 0, project))
    assert emitted == ["s1"]
    sidebar.deleteLater()
    app.processEvents()


def test_icons_render_non_empty_and_follow_theme(app):
    from PySide6.QtGui import QImage

    from openpi.ui import icons, theme

    theme.apply(app, "dark")
    pixmap = icons._render("menu", theme.DIM, 18, 2.0)
    image = pixmap.toImage()
    opaque = sum(1 for y in range(image.height()) for x in range(image.width())
                 if image.pixelColor(x, y).alpha() > 0)
    assert opaque > 0
    assert not icons.themed("settings").isNull()
    assert icons.icon("does-not-exist", "#fff").isNull()


def test_reduced_motion_is_a_bool(app):
    from openpi.ui.motion import reduced_motion

    assert isinstance(reduced_motion(), bool)
