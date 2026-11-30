from openpi.pi import agents


def test_read_parses_frontmatter(tmp_path):
    path = tmp_path / "reviewer.md"
    path.write_text("---\nname: Reviewer\ndescription: Reviews diffs\n---\n\nYou review code.\n")
    agent = agents._read(path, "project")
    assert agent.name == "Reviewer"
    assert agent.description == "Reviews diffs"
    assert agent.scope == "project"


def test_read_falls_back_to_stem_and_first_line(tmp_path):
    path = tmp_path / "planner.md"
    path.write_text("\n# Plan\n\nDraft a plan before coding.\n")
    agent = agents._read(path, "user")
    assert agent.name == "planner"
    assert agent.description == "Draft a plan before coding."


def test_discover_finds_project_agents(tmp_path):
    folder = tmp_path / ".pi" / "agents"
    folder.mkdir(parents=True)
    (folder / "a.md").write_text("---\nname: Alpha\n---\nA\n")
    (folder / "b.md").write_text("Beta agent\n")
    found = {a.name for a in agents.discover(str(tmp_path))}
    assert {"Alpha", "b"} <= found


def test_project_agent_overrides_user_by_name(monkeypatch, tmp_path):
    home = tmp_path / "home"
    user_dir = home / ".pi" / "agent" / "agents"
    user_dir.mkdir(parents=True)
    (user_dir / "same.md").write_text("---\nname: Shared\ndescription: user one\n---\n")
    project = tmp_path / "project"
    project_dir = project / ".pi" / "agents"
    project_dir.mkdir(parents=True)
    (project_dir / "same.md").write_text("---\nname: Shared\ndescription: project one\n---\n")

    monkeypatch.setattr(agents.Path, "home", classmethod(lambda cls: home))
    [found] = [a for a in agents.discover(str(project)) if a.name == "Shared"]
    assert found.description == "project one"
    assert found.scope == "project"
