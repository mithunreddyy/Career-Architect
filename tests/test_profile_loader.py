from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from career_architect.paths import load_project_paths
from career_architect.services.profile_loader import ProfileLoader


class ProfileLoaderTest(unittest.TestCase):
    def test_loader_extracts_metadata_from_section_heading(self) -> None:
        fixture_root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            self._copy_fixture_subset(fixture_root, temp_root)
            loader = ProfileLoader(load_project_paths(temp_root))
            snapshot = loader.build_snapshot()
            matching_entries = [entry for entry in snapshot.resumes if entry.organization == "Platform and Automation Team"]
            self.assertEqual(len(matching_entries), 1)
            self.assertEqual(matching_entries[0].date_range, "Jan 2022 - Present")
            self.assertIn("AWS", matching_entries[0].tech_stack)

    def _copy_fixture_subset(self, source_root: Path, target_root: Path) -> None:
        for relative_path in ["pyproject.toml", "src", "source_materials", "templates"]:
            source = source_root / relative_path
            destination = target_root / relative_path
            if source.is_dir():
                self._copy_tree(source, destination)
            else:
                destination.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")

    def _copy_tree(self, source: Path, target: Path) -> None:
        target.mkdir(parents=True, exist_ok=True)
        for child in source.iterdir():
            if child.name == "__pycache__":
                continue
            destination = target / child.name
            if child.is_dir():
                self._copy_tree(child, destination)
            else:
                destination.write_bytes(child.read_bytes())


if __name__ == "__main__":
    unittest.main()
