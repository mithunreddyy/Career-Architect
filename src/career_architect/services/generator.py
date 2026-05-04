from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from career_architect.models import (
    GeneratedDocuments,
    IdentityProfile,
    JobDescription,
    MatchResult,
    ProfileSnapshot,
    ResumeExperienceItem,
    ResumeProjectItem,
    ResumeRenderModel,
    ResumeSkillGroup,
)
from career_architect.services.latex_renderer import LatexResumeRenderer
from career_architect.text import dedupe_keep_order

ACTION_UPGRADES = {
    "built": "architected and delivered",
    "implemented": "shipped with production durability",
    "led": "drove end-to-end",
    "created": "designed and launched",
    "improved": "raised decision throughput for",
    "worked": "partnered cross-functionally on",
}

SKILL_DISPLAY_NAMES = {
    "python": "Python",
    "typescript": "TypeScript",
    "javascript": "JavaScript",
    "sql": "SQL",
    "bash": "Bash",
    "llm": "LLM",
    "rag": "RAG",
    "nlp": "NLP",
    "fastapi": "FastAPI",
    "postgres": "Postgres",
    "mysql": "MySQL",
    "docker": "Docker",
    "aws": "AWS",
    "gcp": "GCP",
    "azure": "Azure",
    "react": "React",
    "next.js": "Next.js",
    "node": "Node.js",
    "ci/cd": "CI/CD",
    "machine learning": "Machine Learning",
    "deep learning": "Deep Learning",
    "computer vision": "Computer Vision",
    "observability": "Observability",
    "distributed systems": "Distributed Systems",
}


class DocumentGenerator:
    """DocumentGenerator class."""
    def __init__(self, template_root: Path) -> None:
        """Execute __init__."""
        self.template_root = template_root
        self.latex_renderer = LatexResumeRenderer(template_root)

    def generate(
        self,
        snapshot: ProfileSnapshot,
        job: JobDescription,
        matches: list[MatchResult],
        company_override: str | None = None,
        role_override: str | None = None,
    ) -> GeneratedDocuments:
        """Execute generate."""
        company = company_override or job.company
        role = role_override or job.title
        summary = self._resume_summary(snapshot.identity, job, matches)
        resume_model = self._build_resume_model(snapshot, job, matches, summary)
        resume_markdown = self._load_template("resume_template.md").format(
            full_name=snapshot.identity.full_name,
            email=snapshot.identity.email,
            phone=snapshot.identity.phone,
            location=snapshot.identity.location,
            linkedin=snapshot.identity.linkedin,
            github=snapshot.identity.github,
            summary=summary,
            target_role=role,
            target_company=company,
            skills_block=self._markdown_skills_block(resume_model.skill_groups),
            experience_block=self._markdown_experience_block(resume_model.experience_items),
            projects_block=self._markdown_projects_block(resume_model.project_items),
            education_block=self._markdown_education_block(snapshot.identity),
        )
        resume_tex = self.latex_renderer.render(
            resume_model,
            template_name=snapshot.identity.preferences.template,
        )
        cover_letter_markdown = self._load_template("cover_letter_template.md").format(
            full_name=snapshot.identity.full_name,
            role=role,
            company=company,
            intro=self._cover_intro(snapshot.identity, job, matches),
            middle=self._cover_middle(job, matches),
            closing=self._cover_closing(snapshot.identity, job),
        )
        cover_letter_tex = self._render_cover_letter_tex(
            full_name=snapshot.identity.full_name,
            location=snapshot.identity.location,
            email=snapshot.identity.email,
            phone=snapshot.identity.phone,
            intro=self._cover_intro(snapshot.identity, job, matches),
            middle=self._cover_middle(job, matches),
            closing=self._cover_closing(snapshot.identity, job),
        )
        interview_prep_markdown = self._build_interview_prep(job, matches)
        extra_questions_markdown = self._build_extra_questions(job, matches)
        rewritten = self._maybe_rewrite_with_ollama(
            job,
            resume_markdown,
            resume_tex,
            cover_letter_markdown,
            cover_letter_tex,
        )
        return rewritten or GeneratedDocuments(
            resume_markdown=resume_markdown,
            resume_tex=resume_tex,
            cover_letter_markdown=cover_letter_markdown,
            cover_letter_tex=cover_letter_tex,
            interview_prep_markdown=interview_prep_markdown,
            extra_questions_markdown=extra_questions_markdown,
        )

    def _load_template(self, template_name: str) -> str:
        """Execute _load_template."""
        return (self.template_root / template_name).read_text(encoding="utf-8")

    def _resume_summary(self, identity: IdentityProfile, job: JobDescription, matches: list[MatchResult]) -> str:
        """Execute _resume_summary."""
        strengths = ", ".join(identity.core_strengths[:3]) if identity.core_strengths else "systems thinking, execution, and ownership"
        overlap = dedupe_keep_order([keyword for match in matches for keyword in match.overlap_keywords])[:5]
        overlap_phrase = ", ".join(overlap) if overlap else "product delivery and measurable impact"
        years_phrase = (
            f"with alignment to roles seeking {job.years_experience}+ years of experience"
            if job.years_experience is not None
            else "with experience that maps cleanly to the role"
        )
        return (
            f"{identity.full_name} is an engineer focused on {strengths}, with evidence across {overlap_phrase}. "
            f"This resume is tuned for a {job.seniority} {job.category} opportunity {years_phrase}."
        )

    def _build_resume_model(
        self,
        snapshot: ProfileSnapshot,
        job: JobDescription,
        matches: list[MatchResult],
        summary: str,
    ) -> ResumeRenderModel:
        """Execute _build_resume_model."""
        experience_items = self._build_experience_items(matches)
        project_items = self._build_project_items(matches)
        skill_groups = self._build_skill_groups(snapshot.identity, job, matches)
        return ResumeRenderModel(
            full_name=snapshot.identity.full_name,
            location=snapshot.identity.location,
            linkedin_url=snapshot.identity.linkedin,
            linkedin_label=self._profile_label(snapshot.identity.linkedin),
            phone=snapshot.identity.phone,
            email=snapshot.identity.email,
            github_url=snapshot.identity.github,
            github_label=self._profile_label(snapshot.identity.github),
            summary=summary,
            skill_groups=skill_groups,
            experience_items=experience_items,
            project_items=project_items,
            education_items=snapshot.identity.education,
        )

    def _cover_intro(self, identity: IdentityProfile, job: JobDescription, matches: list[MatchResult]) -> str:
        """Execute _cover_intro."""
        strongest = matches[0].entry.title if matches else "hands-on delivery work"
        return (
            f"I’m excited to apply for the {job.title} role because the scope aligns closely with my background in "
            f"{', '.join(identity.core_strengths[:3]) or 'engineering ownership'}, especially work captured in {strongest}."
        )

    def _cover_middle(self, job: JobDescription, matches: list[MatchResult]) -> str:
        """Execute _cover_middle."""
        evidence = []
        for match in matches[:3]:
            evidence.append(
                f"{match.entry.title} shows relevant depth in {', '.join(match.overlap_keywords[:3]) or 'delivery'}, "
                f"including {self._upgrade_language(match.entry.bullets[0])}"
            )
        evidence_text = " ".join(evidence)
        tone = {
            "startup": "I can be effective in ambiguous, fast-moving environments and help turn direction into shipped outcomes.",
            "scale-up": "I enjoy bringing structure to growth-stage systems while keeping teams moving quickly.",
            "big-tech": "I am comfortable operating with rigor, cross-team alignment, and durable engineering standards.",
        }.get(job.company_type, "I focus on dependable execution and measurable impact.")
        return f"{evidence_text} {tone}"

    def _cover_closing(self, identity: IdentityProfile, job: JobDescription) -> str:
        """Execute _cover_closing."""
        return (
            f"I would welcome the chance to discuss how my background can support {job.company} as the team builds "
            f"toward its next stage. You can reach me at {identity.email} or {identity.phone}."
        )

    def _build_interview_prep(self, job: JobDescription, matches: list[MatchResult]) -> str:
        """Execute _build_interview_prep."""
        lines = ["# Interview Prep", "", "## Likely Questions", ""]
        for responsibility in job.responsibilities[:5]:
            lines.append(f"- Tell me about a time you handled work related to: {responsibility}")
        lines.extend(["", "## Evidence To Rehearse", ""])
        for match in matches[:5]:
            lines.append(f"- {match.entry.title}: {match.entry.bullets[0]}")
        return "\n".join(lines).strip() + "\n"

    def _build_extra_questions(self, job: JobDescription, matches: list[MatchResult]) -> str:
        """Execute _build_extra_questions."""
        strongest = matches[0].entry if matches else None
        lines = [
            "# Application Questions",
            "",
            "## Why this role?",
            job.summary,
            "",
            "## Why are you a strong fit?",
        ]
        if strongest is not None:
            lines.append(
                f"My background includes directly relevant evidence from {strongest.title}, where I {strongest.bullets[0].rstrip('.')}. "
                f"That maps well to the role's need for {', '.join(job.skills[:3]) or 'high-leverage execution'}."
            )
        else:
            lines.append("My background reflects the mix of ownership, execution, and adaptability this role requires.")
        return "\n".join(lines).strip() + "\n"

    def _upgrade_language(self, bullet: str) -> str:
        """Execute _upgrade_language."""
        rewritten = bullet
        for source, target in ACTION_UPGRADES.items():
            if rewritten.lower().startswith(source):
                rewritten = target + rewritten[len(source):]
                break
        return rewritten.rstrip(".") + "."

    def _build_experience_items(self, matches: list[MatchResult]) -> list[ResumeExperienceItem]:
        """Execute _build_experience_items."""
        items: list[ResumeExperienceItem] = []
        seen_entry_ids: set[str] = set()
        for match in matches:
            if match.entry.source_kind != "resume" or match.entry.entry_id in seen_entry_ids:
                continue
            seen_entry_ids.add(match.entry.entry_id)
            bullets = [self._upgrade_language(bullet) for bullet in match.entry.bullets[:3]]
            items.append(
                ResumeExperienceItem(
                    title=match.entry.title,
                    organization=match.entry.organization,
                    location=match.entry.location,
                    date_range=match.entry.date_range or "Dates available on request",
                    bullets=bullets,
                    tech_stack=match.entry.tech_stack,
                )
            )
            if len(items) >= 4:
                break
        return items

    def _build_project_items(self, matches: list[MatchResult]) -> list[ResumeProjectItem]:
        """Execute _build_project_items."""
        items: list[ResumeProjectItem] = []
        for match in matches:
            if match.entry.source_kind != "project":
                continue
            bullets = [self._upgrade_language(bullet) for bullet in match.entry.bullets[:2]]
            items.append(
                ResumeProjectItem(
                    name=match.entry.title,
                    date_range=match.entry.date_range or "Selected Work",
                    bullets=bullets,
                    tech_stack=match.entry.tech_stack or match.entry.skills,
                )
            )
            if len(items) >= 3:
                break
        return items

    def _build_skill_groups(
        self,
        identity: IdentityProfile,
        job: JobDescription,
        matches: list[MatchResult],
    ) -> list[ResumeSkillGroup]:
        """Execute _build_skill_groups."""
        combined_skills = dedupe_keep_order(
            [
                *job.skills,
                *identity.core_strengths,
                *[skill for match in matches for skill in match.entry.skills],
                *[skill for match in matches for skill in match.entry.tech_stack],
            ]
        )
        categories: dict[str, list[str]] = {
            "Languages": [],
            "Applied AI": [],
            "Platform and Data": [],
            "Product Engineering": [],
        }
        for skill in combined_skills:
            lowered = skill.lower()
            if lowered in {"python", "typescript", "javascript", "sql", "bash"}:
                categories["Languages"].append(skill)
            elif lowered in {"llm", "rag", "nlp", "machine learning", "deep learning", "computer vision", "pandas", "tensorflow", "pytorch", "scikit-learn"}:
                categories["Applied AI"].append(skill)
            elif lowered in {"docker", "kubernetes", "aws", "gcp", "azure", "postgres", "mysql", "redis", "airflow", "spark", "terraform"}:
                categories["Platform and Data"].append(skill)
            else:
                categories["Product Engineering"].append(skill)
        groups = [
            ResumeSkillGroup(label=label, skills=[self._display_skill(skill) for skill in dedupe_keep_order(skills)[:8]])
            for label, skills in categories.items()
            if skills
        ]
        return groups

    def _markdown_skills_block(self, skill_groups: list[ResumeSkillGroup]) -> str:
        """Execute _markdown_skills_block."""
        return "\n".join([f"- **{group.label}:** {', '.join(group.skills)}" for group in skill_groups])

    def _markdown_experience_block(self, items: list[ResumeExperienceItem]) -> str:
        """Execute _markdown_experience_block."""
        lines: list[str] = []
        for item in items:
            heading = f"### {item.title}"
            if item.organization:
                heading += f" | {item.organization}"
            lines.extend([heading, f"{item.location} | {item.date_range}".strip(" |")])
            if item.tech_stack:
                lines.append(f"Tech: {', '.join(item.tech_stack)}")
            lines.extend([f"- {bullet}" for bullet in item.bullets])
            lines.append("")
        return "\n".join(lines).strip()

    def _markdown_projects_block(self, items: list[ResumeProjectItem]) -> str:
        """Execute _markdown_projects_block."""
        lines: list[str] = []
        for item in items:
            lines.extend([f"### {item.name}", item.date_range])
            if item.tech_stack:
                lines.append(f"Tech: {', '.join(item.tech_stack)}")
            lines.extend([f"- {bullet}" for bullet in item.bullets])
            lines.append("")
        return "\n".join(lines).strip()

    def _markdown_education_block(self, identity: IdentityProfile) -> str:
        """Execute _markdown_education_block."""
        lines: list[str] = []
        for item in identity.education:
            lines.extend([f"### {item.institution}", f"{item.degree} | {item.location} | {item.date_range}".strip(" |")])
            lines.extend([f"- {detail}" for detail in item.details])
            lines.append("")
        return "\n".join(lines).strip()

    def _profile_label(self, url: str) -> str:
        """Execute _profile_label."""
        normalized = url.rstrip("/")
        if "/" not in normalized:
            return normalized
        return normalized.rsplit("/", 1)[-1] or normalized

    def _display_skill(self, skill: str) -> str:
        """Execute _display_skill."""
        return SKILL_DISPLAY_NAMES.get(skill.lower(), skill)

    def _maybe_rewrite_with_ollama(
        self,
        job: JobDescription,
        resume_markdown: str,
        resume_tex: str,
        cover_letter_markdown: str,
        cover_letter_tex: str,
    ) -> GeneratedDocuments | None:
        """Execute _maybe_rewrite_with_ollama."""
        if os.getenv("CAREER_ARCHITECT_USE_OLLAMA", "0") != "1":
            return None
        model = os.getenv("CAREER_ARCHITECT_OLLAMA_MODEL", "llama3.1")
        payload = {
            "model": model,
            "stream": False,
            "prompt": (
                "Rewrite the following resume and cover letter so they stay truthful, concise, and metrics oriented. "
                "Do not invent facts. Return JSON with keys resume_markdown and cover_letter_markdown.\n\n"
                f"Job summary: {job.summary}\n\nResume:\n{resume_markdown}\n\nCover letter:\n{cover_letter_markdown}"
            ),
        }
        try:
            request = urllib.request.Request(
                url=os.getenv("CAREER_ARCHITECT_OLLAMA_URL", "http://localhost:11434/api/generate"),
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=20) as response:
                body = json.loads(response.read().decode("utf-8"))
            response_text = str(body.get("response", "")).strip()
            generated = json.loads(response_text)
            return GeneratedDocuments(
                resume_markdown=str(generated["resume_markdown"]),
                resume_tex=resume_tex,
                cover_letter_markdown=str(generated["cover_letter_markdown"]),
                cover_letter_tex=cover_letter_tex,
                interview_prep_markdown=self._build_interview_prep(job, []),
                extra_questions_markdown=self._build_extra_questions(job, []),
            )
        except (OSError, urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError):
            return None

    def _latex_escape(self, text: str) -> str:
        """Execute _latex_escape."""
        escape_map = {
            "\\": r"\textbackslash{}",
            "&": r"\&",
            "%": r"\%",
            "$": r"\$",
            "#": r"\#",
            "_": r"\_",
            "{": r"\{",
            "}": r"\}",
            "~": r"\textasciitilde{}",
            "^": r"\textasciicircum{}",
        }
        escaped = text
        for source, target in escape_map.items():
            escaped = escaped.replace(source, target)
        return escaped

    def _render_cover_letter_tex(
        self,
        full_name: str,
        location: str,
        email: str,
        phone: str,
        intro: str,
        middle: str,
        closing: str,
    ) -> str:
        """Execute _render_cover_letter_tex."""
        template = self._load_template("cover_letter_style.tex")
        replacements = {
            "__FULL_NAME__": self._latex_escape(full_name),
            "__LOCATION__": self._latex_escape(location),
            "__EMAIL__": self._latex_escape(email),
            "__EMAIL_URL__": self._latex_escape(f"mailto:{email}"),
            "__PHONE__": self._latex_escape(phone),
            "__INTRO__": self._latex_escape(intro),
            "__MIDDLE__": self._latex_escape(middle),
            "__CLOSING__": self._latex_escape(closing),
        }
        output = template
        for token, value in replacements.items():
            output = output.replace(token, value)
        return output
