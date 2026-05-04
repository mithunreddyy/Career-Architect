from __future__ import annotations

import argparse
from pathlib import Path

from _project_runtime import PROJECT_ROOT

from career_architect.paths import load_project_paths
from career_architect.pipeline import CareerPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Track resume versions for an application.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    save_parser = subparsers.add_parser("save", help="Save a version snapshot.")
    save_parser.add_argument("-m", "--message", required=True, help="Version message.")
    save_parser.add_argument("--path", type=str, help="Application folder. Defaults to the latest application.")

    list_parser = subparsers.add_parser("list", help="List version snapshots.")
    list_parser.add_argument("--path", type=str, help="Application folder. Defaults to the latest application.")

    diff_parser = subparsers.add_parser("diff", help="Diff the latest two snapshots.")
    diff_parser.add_argument("--path", type=str, help="Application folder. Defaults to the latest application.")
    return parser


def resolve_path(pipeline: CareerPipeline, path_arg: str | None) -> Path:
    if path_arg is not None:
        return Path(path_arg)
    latest = pipeline.latest_application_dir()
    if latest is None:
        raise SystemExit("No applications available.")
    return latest


def main() -> None:
    args = build_parser().parse_args()
    pipeline = CareerPipeline(load_project_paths(PROJECT_ROOT))
    application_dir = resolve_path(pipeline, getattr(args, "path", None))
    if args.command == "save":
        print(pipeline.save_version(application_dir, args.message))
        return
    if args.command == "list":
        print(pipeline.list_versions(application_dir))
        return
    print(pipeline.diff_versions(application_dir))


if __name__ == "__main__":
    main()
