from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from career_architect.paths import load_project_paths
from career_architect.pipeline import CareerPipeline
from tests.support import copy_project_fixture


class BatchTest(unittest.TestCase):
    def test_batch_create_and_dry_run(self) -> None:
        fixture_root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            copy_project_fixture(fixture_root, temp_root)
            jobs_dir = temp_root / "jobs"
            jobs_dir.mkdir(parents=True, exist_ok=True)
            (jobs_dir / "job-one.md").write_text(
                """
                Senior AI Engineer
                Requirements:
                - Python, Docker, AWS, and RAG.
                """,
                encoding="utf-8",
            )
            pipeline = CareerPipeline(load_project_paths(temp_root))
            preview = pipeline.batch_create(jobs_dir, dry_run=True)
            created = pipeline.batch_create(jobs_dir, dry_run=False)
            self.assertEqual(len(preview), 1)
            self.assertEqual(len(created), 1)
            self.assertTrue(Path(created[0]).exists())


if __name__ == "__main__":
    unittest.main()
