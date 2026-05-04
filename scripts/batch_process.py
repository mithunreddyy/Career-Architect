from __future__ import annotations

import argparse
import json
from pathlib import Path

from _project_runtime import PROJECT_ROOT

from career_architect.paths import load_project_paths
from career_architect.pipeline import CareerPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Batch process a folder of job descriptions.")
    parser.add_argument("folder", help="Folder containing markdown, text, or HTML job descriptions.")
    parser.add_argument("-n", "--dry-run", action="store_true", help="Preview without creating applications.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    folder_path = Path(args.folder)
    
    if not folder_path.exists() or not folder_path.is_dir():
        import sys
        sys.exit(f"Error: Directory not found at '{folder_path}'")
        
    pipeline = CareerPipeline(load_project_paths(PROJECT_ROOT))
    result = pipeline.batch_create(folder_path, dry_run=bool(args.dry_run))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
