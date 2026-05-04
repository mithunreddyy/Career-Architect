from __future__ import annotations

import unittest

from career_architect.services.job_parser import JobParser

JOB_TEXT = """
Senior Backend Engineer
Remote - US

About the role:
- Build distributed APIs for AI workflows.
- Own backend systems used by product and platform teams.

Requirements:
- 5+ years of Python experience.
- Strong knowledge of FastAPI, Postgres, Docker, and AWS.
- Experience with system design and observability.
"""


class JobParserTest(unittest.TestCase):
    def test_parser_extracts_core_signals(self) -> None:
        parser = JobParser()
        job = parser.parse(JOB_TEXT, source_name="sample")
        self.assertEqual(job.title, "Senior Backend Engineer")
        self.assertEqual(job.seniority, "senior")
        self.assertEqual(job.category, "engineering")
        self.assertEqual(job.years_experience, 5)
        self.assertEqual(job.company, "Target Company")
        self.assertIn("python", job.skills)
        self.assertIn("aws", job.skills)


if __name__ == "__main__":
    unittest.main()
