from __future__ import annotations

import unittest

from career_architect.services.ats import ATSScorer
from career_architect.services.job_parser import JobParser


class ATSScorerTest(unittest.TestCase):
    def test_ats_report_returns_missing_keywords(self) -> None:
        job = JobParser().parse(
            """
            Staff Backend Engineer
            Requirements:
            - Python, Kubernetes, AWS, and observability experience.
            """
        )
        report = ATSScorer().score(job, "# Resume\n\n- Built Python APIs on AWS.")
        self.assertIn("kubernetes", report.missing_keywords)
        self.assertGreaterEqual(report.score, 30)


if __name__ == "__main__":
    unittest.main()
