from __future__ import annotations

import unittest

from career_architect.models import ExperienceEntry
from career_architect.services.job_parser import JobParser
from career_architect.services.retrieval import ExperienceRetriever


class RetrievalTest(unittest.TestCase):
    def test_bm25_prefers_relevant_entry(self) -> None:
        parser = JobParser()
        job = parser.parse(
            """
            Senior Platform Engineer
            Responsibilities:
            - Build Python APIs and Dockerized services.
            Requirements:
            - Experience with Postgres, FastAPI, and AWS.
            """
        )
        entries = [
            ExperienceEntry(
                entry_id="1",
                source_kind="resume",
                source_name="general.md",
                title="API Platform",
                section="Experience",
                text="Built Python FastAPI services backed by Postgres and AWS.",
                bullets=["Built Python FastAPI services backed by Postgres and AWS."],
                skills=["python", "fastapi", "postgres", "aws"],
                tags=["platform"],
            ),
            ExperienceEntry(
                entry_id="2",
                source_kind="project",
                source_name="design.md",
                title="Design System",
                section="Experience",
                text="Created component libraries for marketing pages.",
                bullets=["Created component libraries for marketing pages."],
                skills=["design"],
                tags=["ui"],
            ),
        ]
        retriever = ExperienceRetriever(entries)
        results = retriever.match(job, limit=2)
        self.assertEqual(results[0].entry.entry_id, "1")
        self.assertGreater(results[0].score, results[1].score)


if __name__ == "__main__":
    unittest.main()
