from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True, frozen=True)
class ProjectPaths:
    """ProjectPaths class."""
    root: Path
    source_materials: Path
    resumes: Path
    projects: Path
    applications: Path
    prompts: Path
    templates: Path


def discover_project_root(start: Path | None = None) -> Path:
    """Execute discover_project_root."""
    current = start or Path.cwd()
    resolved = current.resolve()
    for candidate in [resolved, *resolved.parents]:
        if (candidate / "pyproject.toml").exists():
            return candidate
    raise FileNotFoundError("Unable to discover Career Architect project root.")


def load_project_paths(start: Path | None = None) -> ProjectPaths:
    """Execute load_project_paths."""
    root = discover_project_root(start)
    return ProjectPaths(
        root=root,
        source_materials=root / "source_materials",
        resumes=root / "source_materials" / "resumes",
        projects=root / "source_materials" / "projects",
        applications=root / "applications",
        prompts=root / ".prompts",
        templates=root / "templates",
    )
