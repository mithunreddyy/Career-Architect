from __future__ import annotations

from career_architect.models import ATSReport, JobDescription
from career_architect.text import dedupe_keep_order, tokenize


class ATSScorer:
    """ATSScorer class."""
    def score(self, job: JobDescription, resume_markdown: str) -> ATSReport:
        """Execute score."""
        resume_tokens = set(tokenize(resume_markdown))
        job_keywords = dedupe_keep_order([*job.skills, *job.keywords])
        matched = [keyword for keyword in job_keywords if keyword in resume_tokens]
        missing = [keyword for keyword in job_keywords if keyword not in resume_tokens][:12]
        keyword_coverage = len(matched) / max(len(job_keywords), 1)
        title_alignment = 1.0 if any(token in resume_tokens for token in tokenize(job.title)) else 0.5
        responsibility_alignment = (
            len([item for item in job.responsibilities[:5] if any(token in resume_tokens for token in tokenize(item))])
            / max(min(len(job.responsibilities), 5), 1)
        )
        score = round((keyword_coverage * 0.7 + title_alignment * 0.15 + responsibility_alignment * 0.15) * 100)
        recommendations = self._recommendations(job, matched, missing)
        return ATSReport(
            score=score,
            matched_keywords=matched[:15],
            missing_keywords=missing,
            strongest_matches=matched[:5],
            recommendations=recommendations,
        )

    def _recommendations(self, job: JobDescription, matched: list[str], missing: list[str]) -> list[str]:
        """Execute _recommendations."""
        recommendations: list[str] = []
        if missing:
            recommendations.append(f"Add explicit evidence for: {', '.join(missing[:6])}.")
        if job.years_experience is not None:
            recommendations.append(f"Show seniority evidence that supports a {job.years_experience}+ year expectation.")
        if len(matched) < max(len(job.skills) // 2, 2):
            recommendations.append("Bring more of the job's exact technical vocabulary into bullet points and summary.")
        if job.company_type == "startup":
            recommendations.append("Emphasize ambiguity handling, speed, and zero-to-one ownership.")
        if job.company_type == "big-tech":
            recommendations.append("Highlight scale, reliability, and cross-team systems thinking.")
        return recommendations[:5]
