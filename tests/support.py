from __future__ import annotations

import shutil
from pathlib import Path


def copy_project_fixture(source_root: Path, target_root: Path) -> None:
    for relative_path in [
        "pyproject.toml",
        "src",
        "templates",
        "source_materials",
        "applications",
        "scripts",
        ".prompts",
    ]:
        source = source_root / relative_path
        target = target_root / relative_path
        if source.is_dir():
            copy_tree(source, target)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)


def copy_tree(source: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for child in source.iterdir():
        if child.name == "__pycache__":
            continue
        destination = target / child.name
        if child.is_dir():
            copy_tree(child, destination)
        else:
            shutil.copy2(child, destination)
