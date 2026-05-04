from __future__ import annotations

import argparse
import json
from pathlib import Path

from _project_runtime import PROJECT_ROOT

from career_architect.paths import load_project_paths
from career_architect.pipeline import CareerPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build resume artifacts for a selected application.")
    parser.add_argument("path", nargs="?", help="Application folder. Defaults to latest application.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    pipeline = CareerPipeline(load_project_paths(PROJECT_ROOT))
    application_dir = pipeline.latest_application_dir() if args.path is None else Path(args.path)
    if application_dir is None:
        raise SystemExit("No applications available to build.")
    print(json.dumps(pipeline.build(application_dir), indent=2))


if __name__ == "__main__":
    main()
