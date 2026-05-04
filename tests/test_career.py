from __future__ import annotations

import unittest

from career_architect.cli import build_parser


class CareerCliTest(unittest.TestCase):
    def test_cli_exposes_expected_commands(self) -> None:
        parser = build_parser()
        help_text = parser.format_help()
        for command in ["setup", "apply", "build", "list", "status", "ats", "export", "version", "batch", "scrape"]:
            self.assertIn(command, help_text)


if __name__ == "__main__":
    unittest.main()
