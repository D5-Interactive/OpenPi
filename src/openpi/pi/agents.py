"""Agent files: markdown personas pi can append to its system prompt.

pi has no native agent registry, so "agent" here means a markdown file with optional
frontmatter (`name`, `description`). Selecting one restarts the session's pi process with
`--append-system-prompt <file>`; the conversation continues from the session file.

Search order: `~/.pi/agent/agents`, `~/.agents/agents` (user), then `<cwd>/.pi/agents` and
`<cwd>/.agents/agents` (project, which wins on a name clash).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Agent:
    name: str
    path: str
    description: str = ""
    scope: str = "user"


def _agent_dirs(cwd: str | None) -> list[tuple[Path, str]]:
    home = Path.home()
    dirs = [(home / ".pi" / "agent" / "agents", "user"),
            (home / ".agents" / "agents", "user")]
    if cwd:
        dirs.append((Path(cwd) / ".pi" / "agents", "project"))
        dirs.append((Path(cwd) / ".agents" / "agents", "project"))
    return dirs


def _frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    fields = {}
    for line in text[3:end].splitlines():
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = value.strip().strip('"').strip("'")
    return fields


def _read(path: Path, scope: str) -> Agent:
    try:
        text = path.read_text(errors="replace")
    except OSError:
        text = ""
    fields = _frontmatter(text)
    name = fields.get("name") or path.stem
    description = fields.get("description", "")
    if not description:
        body = text
        if text.startswith("---"):
            end = text.find("\n---", 3)
            body = text[end + 4:] if end != -1 else text
        for line in body.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                description = line[:160]
                break
    return Agent(name=name, path=str(path), description=description, scope=scope)


def discover(cwd: str | None = None) -> list[Agent]:
    found: dict[str, Agent] = {}
    for directory, scope in _agent_dirs(cwd):
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.md")):
            agent = _read(path, scope)
            found[agent.name.lower()] = agent
    return sorted(found.values(), key=lambda agent: agent.name.lower())
