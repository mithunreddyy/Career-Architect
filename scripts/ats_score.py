from __future__ import annotations

import argparse
import json
from pathlib import Path

from _project_runtime import PROJECT_ROOT

from career_architect.paths import load_project_paths
from career_architect.pipeline import CareerPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Score ATS alignment for a generated application.")
    parser.add_argument("path", nargs="?", help="Application folder. Defaults to the latest application.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    pipeline = CareerPipeline(load_project_paths(PROJECT_ROOT))
    application_dir = pipeline.latest_application_dir() if args.path is None else Path(args.path)
    if application_dir is None:
        raise SystemExit("No applications available to score.")
    report = pipeline.score_application(application_dir)
    payload = {
        "score": report.score,
        "matched_keywords": report.matched_keywords,
        "missing_keywords": report.missing_keywords,
        "strongest_matches": report.strongest_matches,
        "recommendations": report.recommendations,
    }
    if args.json:
        print(json.dumps(payload, indent=2))
        return
    print(f"ATS score: {report.score}")
    print(f"Matched keywords: {', '.join(report.matched_keywords) or 'none'}")
    print(f"Missing keywords: {', '.join(report.missing_keywords) or 'none'}")
    print("Recommendations:")
    for item in report.recommendations:
        print(f"- {item}")


if __name__ == "__main__":
    main()
