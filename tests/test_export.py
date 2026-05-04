from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from career_architect.paths import load_project_paths
from career_architect.pipeline import CareerPipeline
from tests.support import copy_project_fixture


class ExportTest(unittest.TestCase):
    def test_build_returns_named_artifacts(self) -> None:
        fixture_root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            copy_project_fixture(fixture_root, temp_root)
            pipeline = CareerPipeline(load_project_paths(temp_root))
            record = pipeline.create_application(
                """
                Senior Platform Engineer
                Requirements:
                - Python, FastAPI, Docker, and AWS.
                """
            )
            artifacts = pipeline.build(Path(record.folder_path))
            self.assertIn("txt", artifacts)
            self.assertIn("json", artifacts)
            self.assertIn("html", artifacts)
            self.assertIn("tex", artifacts)
            self.assertTrue(Path(artifacts["tex"]).exists())


if __name__ == "__main__":
    unittest.main()
