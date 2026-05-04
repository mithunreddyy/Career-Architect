from __future__ import annotations

import argparse
import json
from pathlib import Path

from _project_runtime import PROJECT_ROOT

from career_architect.paths import load_project_paths
from career_architect.pipeline import CareerPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Export generated resume artifacts.")
    parser.add_argument("format", nargs="?", default="all", choices=["all", "txt", "json", "html", "tex"], help="Export format to print.")
    parser.add_argument("--path", type=str, help="Application folder. Defaults to the latest application.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    pipeline = CareerPipeline(load_project_paths(PROJECT_ROOT))
    application_dir = pipeline.latest_application_dir() if args.path is None else Path(args.path)
    if application_dir is None:
        raise SystemExit("No applications available to export.")
    artifacts = pipeline.build(application_dir)
    if args.format == "all":
        print(json.dumps(artifacts, indent=2))
        return
    selected = {args.format: artifacts[args.format]}
    print(json.dumps(selected, indent=2))


if __name__ == "__main__":
    main()
