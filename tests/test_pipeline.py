from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from career_architect.paths import load_project_paths
from career_architect.pipeline import CareerPipeline


class PipelineTest(unittest.TestCase):
    def test_pipeline_creates_application_outputs(self) -> None:
        fixture_root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            self._copy_project_fixture(fixture_root, temp_root)
            pipeline = CareerPipeline(load_project_paths(temp_root))
            record = pipeline.create_application(
                """
                Senior AI Engineer
                About the role:
                - Build AI workflows and retrieval systems.
                Requirements:
                - Python, FastAPI, Docker, and AWS experience.
                """
            )
            application_dir = Path(record.folder_path)
            self.assertTrue((application_dir / "resume.md").exists())
            self.assertTrue((application_dir / "resume.tex").exists())
            self.assertTrue((application_dir / "cover_letter.md").exists())
            self.assertTrue((application_dir / "ats_report.json").exists())
            resume_tex = (application_dir / "resume.tex").read_text(encoding="utf-8")
            self.assertIn(r"\sectionwithicon{\faBriefcase}{Experience}", resume_tex)
            self.assertNotIn("__FULL_NAME__", resume_tex)
            ats_payload = json.loads((application_dir / "ats_report.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(int(ats_payload["score"]), 40)

    def _copy_project_fixture(self, source_root: Path, target_root: Path) -> None:
        for relative_path in [
            "pyproject.toml",
            "src",
            "templates",
            "source_materials",
            "applications",
        ]:
            source = source_root / relative_path
            target = target_root / relative_path
            if source.is_dir():
                self._copy_tree(source, target)
            else:
                target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")

    def _copy_tree(self, source: Path, target: Path) -> None:
        target.mkdir(parents=True, exist_ok=True)
        for child in source.iterdir():
            if child.name == "__pycache__":
                continue
            destination = target / child.name
            if child.is_dir():
                self._copy_tree(child, destination)
            else:
                shutil.copy2(child, destination)


if __name__ == "__main__":
    unittest.main()
