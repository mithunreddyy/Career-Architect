from __future__ import annotations

import re
from pathlib import Path

from career_architect.models import (
    EducationRecord,
    ResumeExperienceItem,
    ResumeProjectItem,
    ResumeRenderModel,
    ResumeSkillGroup,
)

LATEX_ESCAPE_MAP = {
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


class LatexResumeRenderer:
    """LatexResumeRenderer class."""
    def __init__(self, template_root: Path) -> None:
        """Execute __init__."""
        self.template_root = template_root

    def render(self, resume: ResumeRenderModel, template_name: str = "default") -> str:
        """Execute render."""
        template = self._template_path(template_name).read_text(encoding="utf-8")
        replacements = {
            "__FULL_NAME__": self._escape(resume.full_name),
            "__LOCATION__": self._escape(resume.location),
            "__LINKEDIN_URL__": self._escape_url(resume.linkedin_url),
            "__LINKEDIN_LABEL__": self._escape(resume.linkedin_label),
            "__PHONE__": self._escape(resume.phone),
            "__EMAIL__": self._escape(resume.email),
            "__EMAIL_URL__": self._escape_url(f"mailto:{resume.email}"),
            "__GITHUB_URL__": self._escape_url(resume.github_url),
            "__GITHUB_LABEL__": self._escape(resume.github_label),
            "__EDUCATION_SECTION__": self._render_education(resume.education_items),
            "__SKILLS_SECTION__": self._render_skill_groups(resume.skill_groups),
            "__EXPERIENCE_SECTION__": self._render_experience(resume.experience_items),
            "__PROJECTS_SECTION__": self._render_projects(resume.project_items),
        }
        output = template
        for token, value in replacements.items():
            output = output.replace(token, value)
        return output

    def _template_path(self, template_name: str) -> Path:
        """Execute _template_path."""
        template_map = {
            "default": "style.tex",
            "style": "style.tex",
            "minimal": "minimal.tex",
            "creative": "creative.tex",
            "executive": "executive.tex",
        }
        filename = template_map.get(template_name.lower(), "style.tex")
        return self.template_root / filename

    def _render_education(self, items: list[EducationRecord]) -> str:
        """Execute _render_education."""
        rendered = [self._render_education_item(item) for item in items]
        return "\n\n".join(rendered) if rendered else self._render_fallback("Education details available in source materials.")

    def _render_education_item(self, item: EducationRecord) -> str:
        """Execute _render_education_item."""
        header_title = self._compose_header(item.institution, item.location)
        lines = [
            r"\begin{entryheader}",
            rf"    \textbf{{{header_title}}} \hfill {self._escape(item.date_range)}",
            r"\end{entryheader}",
            self._escape(item.degree),
        ]
        if item.details:
            lines.append(r"\begin{itemize}")
            lines.extend([rf"    \item {self._escape(detail)}" for detail in item.details])
            lines.append(r"\end{itemize}")
        return "\n".join(lines)

    def _render_skill_groups(self, groups: list[ResumeSkillGroup]) -> str:
        """Execute _render_skill_groups."""
        if not groups:
            return self._render_fallback("Technical breadth available from source materials.")
        lines = [r"\begin{itemize}"]
        for group in groups:
            joined = ", ".join(self._escape(skill) for skill in group.skills)
            lines.append(rf"    \item \textbf{{{self._escape(group.label)}:}} {joined}")
        lines.append(r"\end{itemize}")
        return "\n".join(lines)

    def _render_experience(self, items: list[ResumeExperienceItem]) -> str:
        """Execute _render_experience."""
        if not items:
            return self._render_fallback("Experience can be generated after source material ingestion.")
        return "\n\n".join([self._render_experience_item(item) for item in items])

    def _render_experience_item(self, item: ResumeExperienceItem) -> str:
        """Execute _render_experience_item."""
        header_title = self._compose_title_line(item.title, item.organization, item.location)
        lines = [
            r"\begin{entryheader}",
            rf"    \textbf{{{header_title}}} \hfill {self._escape(item.date_range)}",
            r"\end{entryheader}",
        ]
        if item.tech_stack:
            lines.append(f"({', '.join(self._escape(skill) for skill in item.tech_stack)})")
        lines.append(r"\begin{itemize}")
        lines.extend([rf"    \item {self._escape(bullet)}" for bullet in item.bullets])
        lines.append(r"\end{itemize}")
        return "\n".join(lines)

    def _render_projects(self, items: list[ResumeProjectItem]) -> str:
        """Execute _render_projects."""
        if not items:
            return self._render_fallback("Projects can be generated after project case studies are added.")
        return "\n\n".join([self._render_project_item(item) for item in items])

    def _render_project_item(self, item: ResumeProjectItem) -> str:
        """Execute _render_project_item."""
        lines = [
            r"\begin{entryheader}",
            rf"    \textbf{{{self._escape(item.name)}}} \hfill {self._escape(item.date_range)}",
            r"\end{entryheader}",
        ]
        if item.tech_stack:
            lines.append(f"({', '.join(self._escape(skill) for skill in item.tech_stack)})")
        lines.append(r"\begin{itemize}")
        lines.extend([rf"    \item {self._escape(bullet)}" for bullet in item.bullets])
        lines.append(r"\end{itemize}")
        return "\n".join(lines)

    def _render_fallback(self, text: str) -> str:
        """Execute _render_fallback."""
        return "\n".join([r"\begin{itemize}", rf"    \item {self._escape(text)}", r"\end{itemize}"])

    def _compose_header(self, institution: str, location: str) -> str:
        """Execute _compose_header."""
        if location:
            return f"{self._escape(institution)} - {self._escape(location)}"
        return self._escape(institution)

    def _compose_title_line(self, title: str, organization: str, location: str) -> str:
        """Execute _compose_title_line."""
        if organization and location:
            return f"{self._escape(title)}: {self._escape(organization)} ({self._escape(location)})"
        if organization:
            return f"{self._escape(title)}: {self._escape(organization)}"
        if location:
            return f"{self._escape(title)} ({self._escape(location)})"
        return self._escape(title)

    def _escape_url(self, value: str) -> str:
        """Execute _escape_url."""
        return re.sub(r"([%# ])", lambda match: LATEX_ESCAPE_MAP.get(match.group(1), match.group(1)), value)

    def _escape(self, value: str) -> str:
        """Execute _escape."""
        escaped = value
        for source, target in LATEX_ESCAPE_MAP.items():
            escaped = escaped.replace(source, target)
        return escaped
