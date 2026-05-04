from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from career_architect.models import (
    EducationRecord,
    ExperienceEntry,
    IdentityPreferences,
    IdentityProfile,
    ProfileSnapshot,
)
from career_architect.paths import ProjectPaths
from career_architect.text import dedupe_keep_order, split_sentences, tokenize

SKILL_LOOKUP = {
    "python",
    "typescript",
    "javascript",
    "react",
    "next.js",
    "node",
    "fastapi",
    "django",
    "flask",
    "postgres",
    "mysql",
    "redis",
    "docker",
    "kubernetes",
    "aws",
    "gcp",
    "azure",
    "graphql",
    "rest",
    "llm",
    "rag",
    "nlp",
    "machine-learning",
    "pandas",
    "spark",
    "airflow",
    "terraform",
}


class ProfileLoader:
    """ProfileLoader class."""
    def __init__(self, paths: ProjectPaths) -> None:
        """Execute __init__."""
        self.paths = paths

    def load_identity(self) -> IdentityProfile:
        """Execute load_identity."""
        identity_path = self.paths.source_materials / "identity.json"
        payload = json.loads(identity_path.read_text(encoding="utf-8"))
        preferences_payload = payload.get("preferences", {})
        preferences = IdentityPreferences(
            language=str(preferences_payload.get("language", "en")),
            resume_style=str(preferences_payload.get("resume_style", "modern_builder")),
            tone=str(preferences_payload.get("tone", "professional")),
            template=str(preferences_payload.get("template", "default")),
        )
        education = [
            EducationRecord(
                institution=str(item.get("institution", "")),
                degree=str(item.get("degree", "")),
                location=str(item.get("location", "")),
                date_range=str(item.get("date_range", "")),
                details=[str(detail) for detail in item.get("details", [])],
            )
            for item in payload.get("education", [])
        ]
        return IdentityProfile(
            full_name=str(payload.get("full_name", "")),
            email=str(payload.get("email", "")),
            phone=str(payload.get("phone", "")),
            location=str(payload.get("location", "")),
            linkedin=str(payload.get("linkedin", "")),
            github=str(payload.get("github", "")),
            summary=str(payload.get("summary", "")),
            target_titles=[str(item) for item in payload.get("target_titles", [])],
            core_strengths=[str(item) for item in payload.get("core_strengths", [])],
            education=education,
            preferences=preferences,
        )

    def build_snapshot(self) -> ProfileSnapshot:
        """Execute build_snapshot."""
        identity = self.load_identity()
        resumes = self._load_markdown_entries(self.paths.resumes, "resume")
        projects = self._load_markdown_entries(self.paths.projects, "project")
        return ProfileSnapshot(
            identity=identity,
            resumes=resumes,
            projects=projects,
            all_entries=[*resumes, *projects],
        )

    def refresh_master_experience(self) -> Path:
        """Execute refresh_master_experience."""
        snapshot = self.build_snapshot()
        master_path = self.paths.source_materials / "master_experience.md"
        lines = [
            "# Master Experience Lake",
            "",
            f"Generated from {len(snapshot.resumes)} resume files and {len(snapshot.projects)} project files.",
            "",
        ]
        for entry in snapshot.all_entries:
            lines.append(f"## {entry.title} [{entry.source_kind}]")
            lines.append(f"- Source: {entry.source_name}")
            lines.append(f"- Section: {entry.section}")
            if entry.organization:
                lines.append(f"- Organization: {entry.organization}")
            if entry.date_range:
                lines.append(f"- Dates: {entry.date_range}")
            if entry.location:
                lines.append(f"- Location: {entry.location}")
            if entry.skills:
                lines.append(f"- Skills: {', '.join(entry.skills)}")
            if entry.tech_stack:
                lines.append(f"- Tech Stack: {', '.join(entry.tech_stack)}")
            lines.extend([f"- {bullet}" for bullet in entry.bullets[:4]])
            lines.append("")
        master_path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
        return master_path

    def snapshot_as_json(self) -> str:
        """Execute snapshot_as_json."""
        snapshot = self.build_snapshot()
        return json.dumps(asdict(snapshot), indent=2)

    def _load_markdown_entries(self, folder: Path, source_kind: str) -> list[ExperienceEntry]:
        """Execute _load_markdown_entries."""
        entries: list[ExperienceEntry] = []
        for path in sorted(folder.glob("*.md")):
            entries.extend(self._extract_entries_from_markdown(path, source_kind))
        return entries

    def _extract_entries_from_markdown(self, path: Path, source_kind: str) -> list[ExperienceEntry]:
        """Execute _extract_entries_from_markdown."""
        raw_text = path.read_text(encoding="utf-8")
        lines = raw_text.splitlines()
        active_section = "overview"
        section_lines: list[str] = []
        sections: list[tuple[str, list[str]]] = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("#"):
                if section_lines:
                    sections.append((active_section, section_lines))
                    section_lines = []
                active_section = stripped.lstrip("#").strip() or active_section
                continue
            section_lines.append(line)
        if section_lines:
            sections.append((active_section, section_lines))

        entries: list[ExperienceEntry] = []
        for index, (section, section_content) in enumerate(sections):
            metadata = self._parse_heading_metadata(section)
            tech_stack, filtered_lines = self._extract_tech_stack(section_content)
            bullets = [
                line.strip()[1:].strip()
                for line in filtered_lines
                if line.strip().startswith(("-", "*"))
            ]
            if not bullets:
                section_text = "\n".join(filtered_lines).strip()
                bullets = split_sentences(section_text)[:4]
            if not bullets:
                continue
            combined_text = " ".join(bullets)
            skills = self._extract_skills(" ".join([combined_text, " ".join(tech_stack)]))
            title = metadata["title"] or path.stem.replace("-", " ").replace("_", " ").title()
            entry = ExperienceEntry(
                entry_id=f"{path.stem}-{index}",
                source_kind=source_kind,
                source_name=path.name,
                title=title,
                section=section,
                text=combined_text,
                bullets=bullets,
                skills=skills,
                tags=dedupe_keep_order([section, metadata["organization"], *skills, source_kind]),
                organization=metadata["organization"],
                date_range=metadata["date_range"],
                location=metadata["location"],
                tech_stack=tech_stack,
            )
            entries.append(entry)
        return entries

    def _extract_skills(self, text: str) -> list[str]:
        """Execute _extract_skills."""
        tokens = tokenize(text)
        skills = [token for token in tokens if token in SKILL_LOOKUP]
        return dedupe_keep_order(skills)

    def _parse_heading_metadata(self, heading: str) -> dict[str, str]:
        """Execute _parse_heading_metadata."""
        parts = [part.strip() for part in heading.split("|")]
        primary = parts[0] if parts else heading
        organization = ""
        if "@" in primary:
            title, organization = [item.strip() for item in primary.split("@", 1)]
        elif ": " in primary and primary.lower().count("engineer") > 0:
            title, organization = [item.strip() for item in primary.split(": ", 1)]
        else:
            title = primary
        date_range = parts[1] if len(parts) >= 2 else ""
        location = parts[2] if len(parts) >= 3 else ""
        return {
            "title": title,
            "organization": organization,
            "date_range": date_range,
            "location": location,
        }

    def _extract_tech_stack(self, section_lines: list[str]) -> tuple[list[str], list[str]]:
        """Execute _extract_tech_stack."""
        filtered: list[str] = []
        tech_stack: list[str] = []
        stack_loaded = False
        for line in section_lines:
            stripped = line.strip()
            if not stack_loaded and stripped.startswith("(") and stripped.endswith(")"):
                tech_stack = [item.strip() for item in stripped[1:-1].split(",") if item.strip()]
                stack_loaded = True
                continue
            filtered.append(line)
        return tech_stack, filtered
