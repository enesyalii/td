"""Project save and load helpers."""

from __future__ import annotations

import json
from pathlib import Path

from gui_builder.models import Project


def save_project(project: Project, path: Path) -> None:
    path.write_text(json.dumps(project.to_dict(), indent=2), encoding="utf-8")


def load_project(path: Path) -> Project:
    data = json.loads(path.read_text(encoding="utf-8"))
    return Project.from_dict(data)
