from __future__ import annotations

from dataclasses import dataclass, field

RoleCategory = str
CompanyType = str


@dataclass(slots=True)
class IdentityPreferences:
    """IdentityPreferences class."""
    language: str = "en"
    resume_style: str = "modern_builder"
    tone: str = "professional"
    template: str = "default"


@dataclass(slots=True)
class EducationRecord:
    """EducationRecord class."""
    institution: str
    degree: str
    location: str = ""
    date_range: str = ""
    details: list[str] = field(default_factory=list)


@dataclass(slots=True)
class IdentityProfile:
    """IdentityProfile class."""
    full_name: str
    email: str
    phone: str
    location: str
    linkedin: str
    github: str
    summary: str = ""
    target_titles: list[str] = field(default_factory=list)
    core_strengths: list[str] = field(default_factory=list)
    education: list[EducationRecord] = field(default_factory=list)
    preferences: IdentityPreferences = field(default_factory=IdentityPreferences)


@dataclass(slots=True)
class JobSection:
    """JobSection class."""
    heading: str
    lines: list[str]


@dataclass(slots=True)
class JobDescription:
    """JobDescription class."""
    source_name: str
    title: str
    company: str
    location: str
    raw_text: str
    cleaned_text: str
    summary: str
    responsibilities: list[str]
    requirements: list[str]
    skills: list[str]
    keywords: list[str]
    seniority: str
    category: RoleCategory
    company_type: CompanyType
    years_experience: int | None
    sections: list[JobSection]


@dataclass(slots=True)
class ExperienceEntry:
    """ExperienceEntry class."""
    entry_id: str
    source_kind: str
    source_name: str
    title: str
    section: str
    text: str
    bullets: list[str]
    skills: list[str]
    tags: list[str]
    organization: str = ""
    date_range: str = ""
    location: str = ""
    tech_stack: list[str] = field(default_factory=list)


@dataclass(slots=True)
class ProfileSnapshot:
    """ProfileSnapshot class."""
    identity: IdentityProfile
    resumes: list[ExperienceEntry]
    projects: list[ExperienceEntry]
    all_entries: list[ExperienceEntry]


@dataclass(slots=True)
class MatchResult:
    """MatchResult class."""
    entry: ExperienceEntry
    score: float
    overlap_keywords: list[str]
    rationale: str


@dataclass(slots=True)
class ATSReport:
    """ATSReport class."""
    score: int
    matched_keywords: list[str]
    missing_keywords: list[str]
    strongest_matches: list[str]
    recommendations: list[str]


@dataclass(slots=True)
class GeneratedDocuments:
    """GeneratedDocuments class."""
    resume_markdown: str
    resume_tex: str
    cover_letter_markdown: str
    cover_letter_tex: str
    interview_prep_markdown: str
    extra_questions_markdown: str


@dataclass(slots=True)
class ApplicationRecord:
    """ApplicationRecord class."""
    application_id: str
    created_at: str
    company: str
    role: str
    folder_name: str
    folder_path: str
    category: str
    company_type: str
    ats_score: int
    top_skills: list[str]
    status: str = "draft"
    date_added: str = ""


@dataclass(slots=True)
class ExportArtifacts:
    """ExportArtifacts class."""
    txt_path: str
    json_path: str
    html_path: str
    tex_path: str
    pdf_path: str | None = None
    docx_path: str | None = None


@dataclass(slots=True)
class ResumeSkillGroup:
    """ResumeSkillGroup class."""
    label: str
    skills: list[str]


@dataclass(slots=True)
class ResumeExperienceItem:
    """ResumeExperienceItem class."""
    title: str
    organization: str
    location: str
    date_range: str
    bullets: list[str]
    tech_stack: list[str] = field(default_factory=list)


@dataclass(slots=True)
class ResumeProjectItem:
    """ResumeProjectItem class."""
    name: str
    date_range: str
    bullets: list[str]
    tech_stack: list[str] = field(default_factory=list)


@dataclass(slots=True)
class ResumeRenderModel:
    """ResumeRenderModel class."""
    full_name: str
    location: str
    linkedin_url: str
    linkedin_label: str
    phone: str
    email: str
    github_url: str
    github_label: str
    summary: str
    skill_groups: list[ResumeSkillGroup]
    experience_items: list[ResumeExperienceItem]
    project_items: list[ResumeProjectItem]
    education_items: list[EducationRecord]


@dataclass(slots=True)
class VersionRecord:
    """VersionRecord class."""
    version_id: str
    created_at: str
    message: str
    resume_path: str
    cover_letter_path: str
