from __future__ import annotations

import concurrent.futures
import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from career_architect.exceptions import CareerArchitectError
from career_architect.logger import logger
from career_architect.models import (
    ApplicationRecord,
    ATSReport,
    ExperienceEntry,
    GeneratedDocuments,
    JobDescription,
    MatchResult,
    ProfileSnapshot,
)
from career_architect.paths import ProjectPaths
from career_architect.services.ats import ATSScorer
from career_architect.services.exporter import Exporter
from career_architect.services.generator import DocumentGenerator
from career_architect.services.job_parser import JobParser
from career_architect.services.profile_loader import ProfileLoader
from career_architect.services.retrieval import ExperienceRetriever
from career_architect.services.scraper import JobScraper, ScrapeResult
from career_architect.services.versioning import VersionTracker
from career_architect.text import slugify


class CareerPipeline:
    """CareerPipeline class."""
    def __init__(self, paths: ProjectPaths) -> None:
        """Execute __init__."""
        self.paths = paths
        self.loader = ProfileLoader(paths)
        self.parser = JobParser()
        self.ats = ATSScorer()
        self.exporter = Exporter()
        self.generator = DocumentGenerator(paths.templates)
        self.scraper = JobScraper()
        self.version_tracker = VersionTracker()

    def setup(self) -> Path:
        """Execute setup."""
        return self.loader.refresh_master_experience()

    def create_application(
        self,
        job_text: str,
        company: str | None = None,
        role: str | None = None,
        source_name: str = "job-description",
    ) -> ApplicationRecord:
        """Execute create_application."""
        logger.info(f"Creating application for {company or 'Unknown'} - {role or 'Unknown'} from {source_name}")
        try:
            snapshot = self.loader.build_snapshot()
            job = self.parser.parse(job_text, source_name=source_name)
            retriever = ExperienceRetriever(snapshot.all_entries)
            matches = retriever.match(job)
            documents = self.generator.generate(snapshot, job, matches, company_override=company, role_override=role)
            ats_report = self.ats.score(job, documents.resume_markdown)
            record = self._write_application(snapshot, job, matches, documents, ats_report, company=company, role=role)
            logger.info(f"Successfully created application at {record.folder_path}")
            return record
        except Exception as e:
            logger.error(f"Failed to create application from {source_name}: {e}", exc_info=True)
            raise CareerArchitectError(f"Application creation failed: {e}") from e

    def build(self, application_dir: Path) -> dict[str, str]:
        """Execute build."""
        snapshot = self.loader.build_snapshot()
        resume_markdown = (application_dir / "resume.md").read_text(encoding="utf-8")
        resume_tex_path = application_dir / "resume.tex"
        if resume_tex_path.exists():
            resume_tex = resume_tex_path.read_text(encoding="utf-8")
        else:
            job = self._load_job_from_analysis(application_dir / "analysis.json")
            matches = self._load_matches(application_dir / "matches.json")
            regenerated = self.generator.generate(snapshot, job, matches, company_override=job.company, role_override=job.title)
            resume_tex = regenerated.resume_tex
        artifacts = self.exporter.export_resume(application_dir, snapshot.identity, resume_markdown, resume_tex)
        output = {
            "txt": artifacts.txt_path,
            "json": artifacts.json_path,
            "html": artifacts.html_path,
            "tex": artifacts.tex_path,
        }
        if artifacts.pdf_path is not None:
            output["pdf"] = artifacts.pdf_path
        if artifacts.docx_path is not None:
            output["docx"] = artifacts.docx_path
        return output

    def latest_application_dir(self) -> Path | None:
        """Execute latest_application_dir."""
        folders = [path for path in self.paths.applications.iterdir() if path.is_dir()]
        return max(folders, key=lambda path: path.stat().st_mtime) if folders else None

    def list_applications(self) -> list[ApplicationRecord]:
        """Execute list_applications."""
        records: list[ApplicationRecord] = []
        for folder in sorted(self.paths.applications.iterdir()):
            if not folder.is_dir():
                continue
            record_path = folder / "application.json"
            if not record_path.exists():
                continue
            payload = json.loads(record_path.read_text(encoding="utf-8"))
            records.append(
                ApplicationRecord(
                    application_id=str(payload["application_id"]),
                    created_at=str(payload["created_at"]),
                    company=str(payload["company"]),
                    role=str(payload["role"]),
                    folder_name=str(payload["folder_name"]),
                    folder_path=str(payload["folder_path"]),
                    category=str(payload["category"]),
                    company_type=str(payload["company_type"]),
                    ats_score=int(payload["ats_score"]),
                    top_skills=list(payload["top_skills"]),
                    status=str(payload.get("status", "draft")),
                    date_added=str(payload.get("date_added", payload["created_at"][:10])),
                )
            )
        return records

    def update_application_status(self, application_dir: Path, new_status: str) -> None:
        """Execute update_application_status."""
        record_path = application_dir / "application.json"
        if not record_path.exists():
            raise CareerArchitectError(f"Application record not found at {record_path}")
            
        payload = json.loads(record_path.read_text(encoding="utf-8"))
        payload["status"] = new_status
        record_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        
        # Also sync frontmatter in job_desc.md
        job_desc = application_dir / "job_desc.md"
        if job_desc.exists():
            content = job_desc.read_text(encoding="utf-8")
            lines = content.split("\n")
            updated = []
            for line in lines:
                if line.startswith("status:"):
                    updated.append(f"status: {new_status}")
                else:
                    updated.append(line)
            job_desc.write_text("\n".join(updated), encoding="utf-8")

    def stats(self) -> dict[str, str]:
        """Execute stats."""
        applications = self.list_applications()
        average_ats = round(sum(item.ats_score for item in applications) / max(len(applications), 1))
        categories = sorted({item.category for item in applications})
        return {
            "applications": str(len(applications)),
            "average_ats": str(average_ats),
            "categories": ", ".join(categories) or "none",
        }

    def validate(self) -> dict[str, str]:
        """Execute validate."""
        snapshot = self.loader.build_snapshot()
        return {
            "identity_present": str(bool(snapshot.identity.full_name and snapshot.identity.email)).lower(),
            "resume_entries": str(len(snapshot.resumes)),
            "project_entries": str(len(snapshot.projects)),
            "master_experience_exists": str((self.paths.source_materials / "master_experience.md").exists()).lower(),
        }

    def score_application(self, application_dir: Path) -> ATSReport:
        """Execute score_application."""
        job = self._load_job_from_analysis(application_dir / "analysis.json")
        resume_markdown = (application_dir / "resume.md").read_text(encoding="utf-8")
        return self.ats.score(job, resume_markdown)

    def save_version(self, application_dir: Path, message: str) -> str:
        """Execute save_version."""
        record = self.version_tracker.save(application_dir, message)
        return json.dumps(asdict(record), indent=2)

    def list_versions(self, application_dir: Path) -> str:
        """Execute list_versions."""
        versions = [asdict(record) for record in self.version_tracker.list_versions(application_dir)]
        return json.dumps(versions, indent=2)

    def diff_versions(self, application_dir: Path) -> str:
        """Execute diff_versions."""
        return self.version_tracker.diff_latest(application_dir)

    def scrape(self, source: str) -> ScrapeResult:
        """Execute scrape."""
        return self.scraper.fetch(source)

    def batch_create(self, folder: Path, dry_run: bool = False) -> list[str]:
        """Execute batch_create."""
        logger.info(f"Starting batch process in {folder} (dry_run={dry_run})")
        created: list[str] = []
        valid_files = [
            p for p in sorted(folder.iterdir())
            if p.is_file() and p.suffix.lower() in {".txt", ".md", ".html", ".htm"}
        ]
        
        if dry_run:
            for path in valid_files:
                created.append(f"Would process {path.name}")
            return created

        def process_file(path: Path) -> str:
            """Execute process_file."""
            logger.debug(f"Batch processing file: {path.name}")
            record = self.create_application(path.read_text(encoding="utf-8"), source_name=path.name)
            return record.folder_path

        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            future_to_path = {executor.submit(process_file, path): path for path in valid_files}
            for future in concurrent.futures.as_completed(future_to_path):
                path = future_to_path[future]
                try:
                    result = future.result()
                    created.append(result)
                except Exception as exc:
                    logger.error(f"{path.name} generated an exception: {exc}")
                    created.append(f"Failed {path.name}")
                    
        logger.info(f"Batch process complete. Processed {len(created)} items.")
        return created

    def _write_application(
        self,
        snapshot: ProfileSnapshot,
        job: JobDescription,
        matches: list[MatchResult],
        documents: GeneratedDocuments,
        ats_report: ATSReport,
        company: str | None = None,
        role: str | None = None,
    ) -> ApplicationRecord:
        """Execute _write_application."""
        created_at = datetime.now(UTC)
        company_name = company or job.company
        role_name = role or job.title
        date_str = created_at.strftime('%Y-%m-%d')
        folder_name = f"{date_str}-{slugify(company_name)}-{slugify(role_name)}"
        application_dir = self.paths.applications / folder_name
        application_dir.mkdir(exist_ok=True)
        
        job_frontmatter = f"---\ncompany: {company_name}\nrole: {role_name}\ndate_added: {date_str}\nstatus: draft\n---\n\n"
        (application_dir / "job_desc.md").write_text(job_frontmatter + job.cleaned_text + "\n", encoding="utf-8")
        
        (application_dir / "resume.md").write_text(documents.resume_markdown, encoding="utf-8")
        (application_dir / "resume.tex").write_text(documents.resume_tex, encoding="utf-8")
        (application_dir / "cover_letter.md").write_text(documents.cover_letter_markdown, encoding="utf-8")
        (application_dir / "cover_letter.tex").write_text(documents.cover_letter_tex, encoding="utf-8")
        (application_dir / "interview_prep.md").write_text(documents.interview_prep_markdown, encoding="utf-8")
        (application_dir / "extra_questions.md").write_text(documents.extra_questions_markdown, encoding="utf-8")
        (application_dir / "analysis.json").write_text(json.dumps(asdict(job), indent=2), encoding="utf-8")
        (application_dir / "matches.json").write_text(json.dumps([asdict(match) for match in matches], indent=2), encoding="utf-8")
        (application_dir / "ats_report.json").write_text(json.dumps(asdict(ats_report), indent=2), encoding="utf-8")
        self.exporter.export_resume(application_dir, snapshot.identity, documents.resume_markdown, documents.resume_tex)
        record = ApplicationRecord(
            application_id=folder_name,
            created_at=created_at.isoformat(),
            company=company_name,
            role=role_name,
            folder_name=folder_name,
            folder_path=str(application_dir),
            category=job.category,
            company_type=job.company_type,
            ats_score=ats_report.score,
            top_skills=job.skills[:8],
            status="draft",
            date_added=date_str,
        )
        (application_dir / "application.json").write_text(json.dumps(asdict(record), indent=2), encoding="utf-8")
        return record

    def _load_job_from_analysis(self, analysis_path: Path) -> JobDescription:
        """Execute _load_job_from_analysis."""
        analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
        return JobDescription(
            source_name=str(analysis["source_name"]),
            title=str(analysis["title"]),
            company=str(analysis["company"]),
            location=str(analysis["location"]),
            raw_text=str(analysis["raw_text"]),
            cleaned_text=str(analysis["cleaned_text"]),
            summary=str(analysis["summary"]),
            responsibilities=[str(item) for item in analysis["responsibilities"]],
            requirements=[str(item) for item in analysis["requirements"]],
            skills=[str(item) for item in analysis["skills"]],
            keywords=[str(item) for item in analysis["keywords"]],
            seniority=str(analysis["seniority"]),
            category=str(analysis["category"]),
            company_type=str(analysis["company_type"]),
            years_experience=int(analysis["years_experience"]) if analysis["years_experience"] is not None else None,
            sections=[],
        )

    def _load_matches(self, matches_path: Path) -> list[MatchResult]:
        """Execute _load_matches."""
        payload = json.loads(matches_path.read_text(encoding="utf-8"))
        matches: list[MatchResult] = []
        for item in payload:
            entry_payload = item["entry"]
            entry = ExperienceEntry(
                entry_id=str(entry_payload["entry_id"]),
                source_kind=str(entry_payload["source_kind"]),
                source_name=str(entry_payload["source_name"]),
                title=str(entry_payload["title"]),
                section=str(entry_payload["section"]),
                text=str(entry_payload["text"]),
                bullets=[str(bullet) for bullet in entry_payload["bullets"]],
                skills=[str(skill) for skill in entry_payload["skills"]],
                tags=[str(tag) for tag in entry_payload["tags"]],
                organization=str(entry_payload.get("organization", "")),
                date_range=str(entry_payload.get("date_range", "")),
                location=str(entry_payload.get("location", "")),
                tech_stack=[str(skill) for skill in entry_payload.get("tech_stack", [])],
            )
            matches.append(
                MatchResult(
                    entry=entry,
                    score=float(item["score"]),
                    overlap_keywords=[str(keyword) for keyword in item["overlap_keywords"]],
                    rationale=str(item["rationale"]),
                )
            )
        return matches
