from __future__ import annotations

import re
from collections import Counter

from career_architect.models import JobDescription, JobSection
from career_architect.text import (
    dedupe_keep_order,
    normalize_whitespace,
    split_sentences,
    tokenize,
    top_terms,
)

ROLE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "engineering": (
        "software",
        "backend",
        "frontend",
        "full-stack",
        "fullstack",
        "platform",
        "ml",
        "machine-learning",
        "data",
        "devops",
        "cloud",
        "api",
        "python",
        "typescript",
        "react",
        "kubernetes",
        "distributed",
    ),
    "business": ("sales", "marketing", "operations", "finance", "strategy", "revenue", "customer"),
    "creative": ("design", "writer", "content", "brand", "creative", "visual"),
    "healthcare": ("clinical", "healthcare", "nurse", "medical", "patient"),
    "academic": ("research", "professor", "phd", "publication", "fellow", "lab"),
}


SKILL_TAXONOMY: tuple[str, ...] = (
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
    "microservices",
    "llm",
    "rag",
    "nlp",
    "pandas",
    "spark",
    "airflow",
    "terraform",
    "ci/cd",
    "machine learning",
    "prompt engineering",
    "system design",
    "observability",
    "testing",
)


REQUIREMENT_CUES = ("requirements", "qualifications", "must have", "you have", "what we need")
RESPONSIBILITY_CUES = ("responsibilities", "what you will do", "what you'll do", "you will", "day to day")


class JobParser:
    """JobParser class."""
    def parse(self, text: str, source_name: str = "job-description") -> JobDescription:
        """Execute parse."""
        cleaned_text = normalize_whitespace(text)
        lines = [line.strip() for line in cleaned_text.splitlines() if line.strip()]
        sections = self._extract_sections(lines)
        title = self._infer_title(lines)
        company = self._infer_company(lines)
        location = self._infer_location(lines)
        responsibilities = self._extract_ranked_points(sections, RESPONSIBILITY_CUES, fallback_limit=8)
        requirements = self._extract_ranked_points(sections, REQUIREMENT_CUES, fallback_limit=8)
        skills = self._extract_skills(cleaned_text)
        category = self._infer_category(title, cleaned_text, skills)
        company_type = self._infer_company_type(cleaned_text)
        seniority = self._infer_seniority(title, cleaned_text)
        years_experience = self._infer_years_experience(cleaned_text)
        keywords = self._extract_keywords(title, cleaned_text, skills, responsibilities, requirements)
        summary = self._build_summary(title, company, responsibilities, requirements, skills)
        return JobDescription(
            source_name=source_name,
            title=title,
            company=company,
            location=location,
            raw_text=text,
            cleaned_text=cleaned_text,
            summary=summary,
            responsibilities=responsibilities,
            requirements=requirements,
            skills=skills,
            keywords=keywords,
            seniority=seniority,
            category=category,
            company_type=company_type,
            years_experience=years_experience,
            sections=sections,
        )

    def _extract_sections(self, lines: list[str]) -> list[JobSection]:
        """Execute _extract_sections."""
        sections: list[JobSection] = []
        heading = "Overview"
        content: list[str] = []
        for line in lines:
            lowered = line.lower()
            is_heading = (
                line.endswith(":")
                or lowered in {"about the role", "responsibilities", "requirements", "qualifications", "about you"}
                or (len(line.split()) <= 6 and lowered.startswith(("about", "requirements", "responsibilities")))
            )
            if is_heading:
                if content:
                    sections.append(JobSection(heading=heading, lines=content))
                    content = []
                heading = line.rstrip(":")
            else:
                content.append(line)
        if content:
            sections.append(JobSection(heading=heading, lines=content))
        return sections or [JobSection(heading="Overview", lines=lines)]

    def _infer_title(self, lines: list[str]) -> str:
        """Execute _infer_title."""
        for line in lines[:5]:
            if 2 <= len(line.split()) <= 9 and not line.endswith("."):
                return line
        return "Target Role"

    def _infer_company(self, lines: list[str]) -> str:
        """Execute _infer_company."""
        patterns = (
            re.compile(r"^company[:\-]\s*(.+)$", re.IGNORECASE),
            re.compile(r"^about\s+(.+)$", re.IGNORECASE),
        )
        for line in lines[:12]:
            lowered = line.lower().strip()
            if lowered in {"about the role", "about the role:", "about you", "about us"}:
                continue
            for pattern in patterns:
                match = pattern.search(line)
                if match:
                    company = match.group(1).strip()
                    if company.lower() in {"the role", "the role:", "you", "us"}:
                        continue
                    return company.split(" - ")[0]
        return "Target Company"

    def _infer_location(self, lines: list[str]) -> str:
        """Execute _infer_location."""
        location_patterns = (
            re.compile(r"(remote|hybrid|onsite)", re.IGNORECASE),
            re.compile(r"[A-Z][a-z]+,\s*[A-Z]{2}"),
        )
        for line in lines[:15]:
            for pattern in location_patterns:
                match = pattern.search(line)
                if match:
                    return match.group(0)
        return "Not specified"

    def _extract_ranked_points(
        self,
        sections: list[JobSection],
        cues: tuple[str, ...],
        fallback_limit: int,
    ) -> list[str]:
        """Execute _extract_ranked_points."""
        matched_lines: list[str] = []
        for section in sections:
            if any(cue in section.heading.lower() for cue in cues):
                matched_lines.extend(section.lines)
        if not matched_lines:
            matched_lines = [line for section in sections for line in section.lines]
        points = self._split_lines_into_points(matched_lines)
        scored_points = sorted(points, key=self._point_score, reverse=True)
        return dedupe_keep_order(scored_points[:fallback_limit])

    def _split_lines_into_points(self, lines: list[str]) -> list[str]:
        """Execute _split_lines_into_points."""
        points: list[str] = []
        for line in lines:
            stripped = line.strip(" -")
            if len(stripped) < 15:
                continue
            if stripped.startswith(("*", "-")):
                stripped = stripped[1:].strip()
            points.extend(split_sentences(stripped) or [stripped])
        return points

    def _point_score(self, point: str) -> int:
        """Execute _point_score."""
        lowered = point.lower()
        cue_score = sum(1 for word in ("build", "design", "lead", "develop", "own", "experience", "system") if word in lowered)
        return cue_score * 10 + len(tokenize(point))

    def _extract_skills(self, text: str) -> list[str]:
        """Execute _extract_skills."""
        lowered = text.lower()
        matched = [skill for skill in SKILL_TAXONOMY if skill in lowered]
        return dedupe_keep_order(matched)

    def _infer_category(self, title: str, text: str, skills: list[str]) -> str:
        """Execute _infer_category."""
        combined = " ".join([title, text, " ".join(skills)]).lower()
        scores: dict[str, int] = {}
        for category, keywords in ROLE_KEYWORDS.items():
            scores[category] = sum(2 if keyword in skills else 1 for keyword in keywords if keyword in combined)
        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        return ranked[0][0] if ranked and ranked[0][1] > 0 else "engineering"

    def _infer_company_type(self, text: str) -> str:
        """Execute _infer_company_type."""
        lowered = text.lower()
        startup_terms = ("startup", "0 to 1", "0-1", "fast-paced", "seed", "series a", "greenfield")
        scale_terms = ("scale", "growth stage", "process", "platform", "multi-team", "hypergrowth")
        enterprise_terms = ("enterprise", "fortune", "global", "at scale", "regulated", "large-scale")
        startup_score = sum(1 for term in startup_terms if term in lowered)
        scale_score = sum(1 for term in scale_terms if term in lowered)
        enterprise_score = sum(1 for term in enterprise_terms if term in lowered)
        if startup_score >= scale_score and startup_score >= enterprise_score and startup_score > 0:
            return "startup"
        if enterprise_score > scale_score:
            return "big-tech"
        return "scale-up"

    def _infer_seniority(self, title: str, text: str) -> str:
        """Execute _infer_seniority."""
        combined = f"{title} {text}".lower()
        if "staff" in combined or "principal" in combined:
            return "staff"
        if "senior" in combined or "lead" in combined:
            return "senior"
        if "manager" in combined:
            return "manager"
        if "intern" in combined or "graduate" in combined:
            return "entry"
        return "mid"

    def _infer_years_experience(self, text: str) -> int | None:
        """Execute _infer_years_experience."""
        matches = re.findall(r"(\d+)\+?\s+years?", text.lower())
        if not matches:
            return None
        return max(int(item) for item in matches)

    def _extract_keywords(
        self,
        title: str,
        text: str,
        skills: list[str],
        responsibilities: list[str],
        requirements: list[str],
    ) -> list[str]:
        """Execute _extract_keywords."""
        weighted_terms = [*skills, *tokenize(title)]
        weighted_terms.extend(top_terms(" ".join(responsibilities), limit=8))
        weighted_terms.extend(top_terms(" ".join(requirements), limit=8))
        counts = Counter(weighted_terms)
        ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        return dedupe_keep_order([term for term, _count in ranked[:20]])

    def _build_summary(
        self,
        title: str,
        company: str,
        responsibilities: list[str],
        requirements: list[str],
        skills: list[str],
    ) -> str:
        """Execute _build_summary."""
        first_resp = responsibilities[0] if responsibilities else "deliver meaningful outcomes"
        first_req = requirements[0] if requirements else "bring relevant experience"
        skill_summary = ", ".join(skills[:5]) if skills else "strong engineering fundamentals"
        return (
            f"{title} at {company} emphasizes {first_resp.lower()} and expects candidates who can "
            f"{first_req.lower()}. Core skill signals: {skill_summary}."
        )
