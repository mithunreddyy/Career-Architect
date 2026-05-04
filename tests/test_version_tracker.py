from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from career_architect.paths import load_project_paths
from career_architect.pipeline import CareerPipeline
from tests.support import copy_project_fixture


class VersionTrackerTest(unittest.TestCase):
    def test_version_save_and_diff(self) -> None:
        fixture_root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            copy_project_fixture(fixture_root, temp_root)
            pipeline = CareerPipeline(load_project_paths(temp_root))
            record = pipeline.create_application(
                """
                Senior Backend Engineer
                Requirements:
                - Python, Postgres, Docker, AWS.
                """
            )
            application_dir = Path(record.folder_path)
            pipeline.save_version(application_dir, "Initial draft")
            resume_path = application_dir / "resume.md"
            updated_resume = resume_path.read_text(encoding="utf-8") + "\n- Added final review bullet.\n"
            resume_path.write_text(updated_resume, encoding="utf-8")
            pipeline.save_version(application_dir, "Updated draft")
            diff_output = pipeline.diff_versions(application_dir)
            self.assertIn("Added final review bullet", diff_output)


if __name__ == "__main__":
    unittest.main()
