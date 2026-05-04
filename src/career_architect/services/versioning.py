from __future__ import annotations

import difflib
import shutil
from datetime import UTC, datetime
from pathlib import Path

from career_architect.models import VersionRecord


class VersionTracker:
    """VersionTracker class."""
    def save(self, application_dir: Path, message: str) -> VersionRecord:
        """Execute save."""
        version_root = application_dir / "versions"
        version_root.mkdir(exist_ok=True)
        timestamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S%f")
        target_dir = version_root / timestamp
        target_dir.mkdir(exist_ok=True)
        resume_source = application_dir / "resume.md"
        cover_source = application_dir / "cover_letter.md"
        resume_target = target_dir / "resume.md"
        cover_target = target_dir / "cover_letter.md"
        shutil.copyfile(resume_source, resume_target)
        shutil.copyfile(cover_source, cover_target)
        manifest = target_dir / "message.txt"
        manifest.write_text(message + "\n", encoding="utf-8")
        return VersionRecord(
            version_id=timestamp,
            created_at=datetime.now(UTC).isoformat(),
            message=message,
            resume_path=str(resume_target),
            cover_letter_path=str(cover_target),
        )

    def list_versions(self, application_dir: Path) -> list[VersionRecord]:
        """Execute list_versions."""
        version_root = application_dir / "versions"
        if not version_root.exists():
            return []
        versions: list[VersionRecord] = []
        for path in sorted(version_root.iterdir()):
            if not path.is_dir():
                continue
            message_path = path / "message.txt"
            message = message_path.read_text(encoding="utf-8").strip() if message_path.exists() else ""
            versions.append(
                VersionRecord(
                    version_id=path.name,
                    created_at=path.name,
                    message=message,
                    resume_path=str(path / "resume.md"),
                    cover_letter_path=str(path / "cover_letter.md"),
                )
            )
        return versions

    def diff_latest(self, application_dir: Path) -> str:
        """Execute diff_latest."""
        versions = self.list_versions(application_dir)
        if len(versions) < 2:
            return "Need at least two saved versions to diff."
        left = Path(versions[-2].resume_path).read_text(encoding="utf-8").splitlines()
        right = Path(versions[-1].resume_path).read_text(encoding="utf-8").splitlines()
        diff = difflib.unified_diff(left, right, fromfile=versions[-2].version_id, tofile=versions[-1].version_id)
        return "\n".join(diff) or "No differences between the latest resume versions."
