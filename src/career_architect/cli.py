from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from career_architect.paths import load_project_paths
from career_architect.pipeline import CareerPipeline


def build_parser() -> argparse.ArgumentParser:
    """Build and return the CLI argument parser."""
    parser = argparse.ArgumentParser(description="Career Architect OSS CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("setup", help="Build the master experience file from source materials.")

    apply_parser = subparsers.add_parser("apply", help="Create a tailored application from a job description.")
    apply_parser.add_argument("--job-file", type=str, help="Path to a markdown or text job description file.")
    apply_parser.add_argument("--company", type=str, help="Override inferred company name.")
    apply_parser.add_argument("--role", type=str, help="Override inferred role title.")

    build_parser_cmd = subparsers.add_parser("build", help="Export build artifacts for an application.")
    build_parser_cmd.add_argument("--path", type=str, help="Application path. Defaults to latest application.")

    subparsers.add_parser("list", help="List applications.")
    subparsers.add_parser("status", help="Show project validation status.")
    subparsers.add_parser("stats", help="Show application statistics.")

    ats_parser = subparsers.add_parser("ats", help="Score the latest or selected application.")
    ats_parser.add_argument("--path", type=str, help="Application path. Defaults to latest application.")

    export_parser = subparsers.add_parser("export", help="Re-export latest or selected application artifacts.")
    export_parser.add_argument("--path", type=str, help="Application path. Defaults to latest application.")

    version_parser = subparsers.add_parser("version", help="Save, list, or diff application versions.")
    version_subparsers = version_parser.add_subparsers(dest="version_command", required=True)
    version_save = version_subparsers.add_parser("save", help="Save a version snapshot.")
    version_save.add_argument("-m", "--message", type=str, required=True, help="Version message.")
    version_save.add_argument("--path", type=str, help="Application path. Defaults to latest application.")
    version_list = version_subparsers.add_parser("list", help="List saved versions.")
    version_list.add_argument("--path", type=str, help="Application path. Defaults to latest application.")
    version_diff = version_subparsers.add_parser("diff", help="Diff latest saved versions.")
    version_diff.add_argument("--path", type=str, help="Application path. Defaults to latest application.")

    batch_parser = subparsers.add_parser("batch", help="Process a folder of job descriptions.")
    batch_parser.add_argument("folder", type=str, help="Folder with job description files.")
    batch_parser.add_argument("-n", "--dry-run", action="store_true", help="Preview without creating applications.")

    scrape_parser = subparsers.add_parser("scrape", help="Scrape a local HTML file or URL into plain text.")
    scrape_parser.add_argument("source", type=str, help="URL or local file path.")
    scrape_parser.add_argument("--create", action="store_true", help="Create an application from the scraped text.")

    return parser


def read_job_text(job_file: str | None) -> tuple[str, str]:
    """Read job description text from a file or stdin."""
    if job_file:
        path = Path(job_file)
        if not path.exists():
            sys.exit(f"Error: Job description file not found at '{path}'")
        return path.read_text(encoding="utf-8"), path.name
    return sys.stdin.read(), "stdin"


def resolve_application_path(pipeline: CareerPipeline, path_arg: str | None) -> Path:
    """Resolve the target application directory, defaulting to the latest."""
    if path_arg:
        return Path(path_arg)
    latest = pipeline.latest_application_dir()
    if latest is None:
        raise FileNotFoundError("No applications available.")
    return latest


def main() -> None:
    """Main entry point for the CLI."""
    parser = build_parser()
    args = parser.parse_args()
    paths = load_project_paths()
    pipeline = CareerPipeline(paths)

    if args.command == "setup":
        print(pipeline.setup())
        return

    if args.command == "apply":
        job_text, source_name = read_job_text(args.job_file)
        record = pipeline.create_application(job_text, company=args.company, role=args.role, source_name=source_name)
        print(json.dumps(asdict(record), indent=2))
        return

    if args.command == "build":
        application_dir = resolve_application_path(pipeline, args.path)
        print(json.dumps(pipeline.build(application_dir), indent=2))
        return

    if args.command == "list":
        print(json.dumps([asdict(record) for record in pipeline.list_applications()], indent=2))
        return

    if args.command == "status":
        print(json.dumps(pipeline.validate(), indent=2))
        return

    if args.command == "stats":
        print(json.dumps(pipeline.stats(), indent=2))
        return

    if args.command == "ats":
        application_dir = resolve_application_path(pipeline, args.path)
        print(json.dumps(asdict(pipeline.score_application(application_dir)), indent=2))
        return

    if args.command == "export":
        application_dir = resolve_application_path(pipeline, args.path)
        print(json.dumps(pipeline.build(application_dir), indent=2))
        return

    if args.command == "version":
        application_dir = resolve_application_path(pipeline, getattr(args, "path", None))
        if args.version_command == "save":
            print(pipeline.save_version(application_dir, args.message))
            return
        if args.version_command == "list":
            print(pipeline.list_versions(application_dir))
            return
        if args.version_command == "diff":
            print(pipeline.diff_versions(application_dir))
            return

    if args.command == "batch":
        folder_path = Path(args.folder)
        if not folder_path.exists() or not folder_path.is_dir():
            sys.exit(f"Error: Directory not found at '{folder_path}'")
        print(json.dumps(pipeline.batch_create(folder_path, dry_run=bool(args.dry_run)), indent=2))
        return

    if args.command == "scrape":
        scraped = pipeline.scrape(args.source)
        if args.create:
            record = pipeline.create_application(scraped.text, source_name=scraped.source)
            print(json.dumps(asdict(record), indent=2))
            return
        print(json.dumps(asdict(scraped), indent=2))
        return


if __name__ == "__main__":
    main()
