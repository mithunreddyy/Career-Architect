from __future__ import annotations

import argparse
import json
from dataclasses import asdict

from _project_runtime import PROJECT_ROOT

from career_architect.paths import load_project_paths
from career_architect.pipeline import CareerPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Scrape a job posting URL or local file.")
    parser.add_argument("source", help="URL or local file path.")
    parser.add_argument("--create", action="store_true", help="Create an application from the scraped job text.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    pipeline = CareerPipeline(load_project_paths(PROJECT_ROOT))
    scraped = pipeline.scrape(args.source)
    if args.create:
        record = pipeline.create_application(scraped.text, source_name=scraped.source)
        print(json.dumps(asdict(record), indent=2))
        return
    print(json.dumps(asdict(scraped), indent=2))


if __name__ == "__main__":
    main()
