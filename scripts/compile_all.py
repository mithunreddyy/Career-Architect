from __future__ import annotations

import json

from _project_runtime import PROJECT_ROOT

from career_architect.paths import load_project_paths
from career_architect.pipeline import CareerPipeline


def main() -> None:
    pipeline = CareerPipeline(load_project_paths(PROJECT_ROOT))
    outputs: dict[str, dict[str, str]] = {}
    for application_dir in sorted(path for path in (PROJECT_ROOT / "applications").iterdir() if path.is_dir()):
        outputs[application_dir.name] = pipeline.build(application_dir)
    print(json.dumps(outputs, indent=2))


if __name__ == "__main__":
    main()
