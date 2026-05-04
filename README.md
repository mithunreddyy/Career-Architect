# Career Architect OSS

Career Architect OSS is a zero-cost, local-first, open-source job application pipeline for generating tailored resumes, cover letters, interview prep, and ATS-friendly exports from a pasted job description and your own source materials.

The project is designed to work without paid APIs. Its default behavior is deterministic and standards-based: parse the job description, rank your evidence, generate structured documents, render a production-style LaTeX resume, and export reusable artifacts. If you want optional AI polish later, you can plug in a local Ollama model without changing the core workflow.

## What this project does

- Parses raw job descriptions into structured role signals such as role category, seniority, company type, core skills, requirements, responsibilities, and keywords.
- Builds an experience lake from markdown resumes and project case studies in `source_materials/`.
- Matches job requirements to your best historical evidence using BM25-style ranking instead of loose keyword matching.
- Generates:
  - tailored `resume.md`
  - rendered `resume.tex`
  - tailored `cover_letter.md`
  - rendered `cover_letter.tex`
  - `interview_prep.md`
  - `extra_questions.md`
  - `ats_report.json`
- Exports ATS-friendly text, JSON, HTML, and LaTeX outputs, with optional PDF and DOCX conversion when local build tools are available.
- Supports version snapshots, batch processing, job scraping, and a small Streamlit dashboard.

## Core design goals

- `Zero recurring cost`: the default pipeline uses the Python standard library and local files.
- `Truthful by construction`: the source materials act as the fact boundary.
- `Production-first structure`: typed models, separated services, CLI wrappers, dedicated tests, and template-driven rendering.
- `Extensible`: prompts, templates, scoring logic, and source schemas can be extended without rewriting the whole system.
- `Local-first`: your resumes, projects, prompts, and outputs stay in your own workspace.

## How it works

### End-to-end flow

1. You maintain structured source materials in `source_materials/identity.json`, `source_materials/resumes/*.md`, and `source_materials/projects/*.md`.
2. `python scripts/career.py setup` reads those files and refreshes `source_materials/master_experience.md`.
3. You paste a job description or pass a file to `python scripts/career.py apply`.
4. The pipeline parses the job description into structured signals.
5. Your resume and project entries are normalized into evidence records.
6. A retrieval layer ranks the strongest evidence against the job.
7. A document generator assembles:
   - role-aligned skills
   - ranked experience bullets
   - project highlights
   - a targeted cover letter
   - interview prep
   - application answers
8. The LaTeX renderer maps the structured resume into the selected `.tex` template.
9. The exporter writes build artifacts into the application folder.
10. ATS scoring is computed against the generated resume and saved for review.

### Processing stages

#### 1. Source ingestion

The profile loader reads:

- `identity.json` for contact info, preferences, core strengths, and education
- `resumes/*.md` for historical work evidence
- `projects/*.md` for project case studies

Resume and project markdown support structured headings such as:

```md
## Senior Software Engineer @ Platform Team | Jan 2022 - Present | Remote
(Python, FastAPI, Postgres, Docker, AWS)
- Built internal tooling that reduced onboarding time by 45%.
- Led backend API automation for multi-team workflows.
```

That heading is parsed into:

- title
- organization
- date range
- location
- tech stack
- bullets

#### 2. Job parsing

The parser extracts:

- title
- company
- location
- responsibilities
- requirements
- skills
- keywords
- seniority
- role category
- company type
- years of experience when present

Supported role categories:

- `engineering`
- `business`
- `creative`
- `healthcare`
- `academic`

Supported company-style inference:

- `startup`
- `scale-up`
- `big-tech`

#### 3. Experience retrieval

The retrieval layer indexes normalized evidence from resumes and projects, then scores that evidence against the parsed job using BM25-style ranking. This helps the system prioritize relevant experience instead of simply copying everything or matching only obvious keywords.

#### 4. Document generation

The generator composes:

- a role-aligned summary
- grouped skills
- ranked experience items
- project highlights
- cover letter sections
- interview prep prompts
- application answers

This layer is deterministic by default. If local Ollama is enabled, the markdown copy can be lightly rewritten for phrasing quality while preserving the same factual inputs.

#### 5. LaTeX rendering

The resume is rendered into a production-style LaTeX template. Template selection is controlled through `identity.json` preferences.

Available template names:

- `default`
- `minimal`
- `creative`
- `executive`

#### 6. Export and build

Each application folder can contain:

- `resume.md`
- `resume.tex`
- `cover_letter.md`
- `cover_letter.tex`
- `job_desc.md`
- `interview_prep.md`
- `extra_questions.md`
- `analysis.json`
- `matches.json`
- `ats_report.json`
- `application.json`
- `exports/resume.txt`
- `exports/resume.json`
- `exports/resume.html`
- optional `exports/resume.pdf`
- optional `exports/resume.docx`

## Project structure

```text
career-architect-oss/
├── .prompts/
│   ├── main_orchestrator.md
│   ├── core/
│   │   ├── application_questions.md
│   │   ├── cover_letter.md
│   │   ├── follow_up.md
│   │   ├── pdf_generator.md
│   │   ├── power_language.md
│   │   ├── quality_gates.md
│   │   ├── role_detector.md
│   │   └── setup.md
│   ├── engineering/
│   ├── business/
│   ├── creative/
│   ├── healthcare/
│   ├── academic/
│   ├── style_guide.md
│   ├── gap_filler.md
│   ├── linkedin_optimizer.md
│   └── career_architect.md
├── applications/
├── scripts/
├── source_materials/
├── src/career_architect/
├── templates/
├── tests/
├── app.py
├── Makefile
├── pyproject.toml
├── requirements.txt
└── README.md
```

## Code architecture

### Runtime modules

- `src/career_architect/models.py`
  - typed dataclasses used across the project
- `src/career_architect/paths.py`
  - project root and folder discovery
- `src/career_architect/text.py`
  - normalization, tokenization, deduplication, and markdown text helpers
- `src/career_architect/pipeline.py`
  - high-level orchestration across services
- `src/career_architect/cli.py`
  - primary CLI command surface

### Services

- `profile_loader.py`
  - loads identity, resumes, projects, education, and master experience data
- `job_parser.py`
  - extracts structured signals from a raw job description
- `retrieval.py`
  - ranks evidence against the job using BM25-style scoring
- `generator.py`
  - builds markdown and LaTeX document content
- `latex_renderer.py`
  - renders structured resume data into the selected LaTeX template
- `ats.py`
  - computes ATS-style keyword and alignment scoring
- `exporter.py`
  - writes TXT, JSON, HTML, TEX, and optional PDF/DOCX artifacts
- `scraper.py`
  - fetches job text from a local file or URL
- `versioning.py`
  - saves, lists, and diffs resume snapshots

## Prompts system

The `.prompts/` tree documents the intended AI-assisted reasoning model for the pipeline and for future orchestration layers.

### Shared core prompts

- `main_orchestrator.md`
- `core/role_detector.md`
- `core/power_language.md`
- `core/quality_gates.md`
- `core/setup.md`
- `core/cover_letter.md`
- `core/follow_up.md`
- `core/pdf_generator.md`
- `core/application_questions.md`

### Role-family packs

- `engineering/`
- `business/`
- `creative/`
- `healthcare/`
- `academic/`

### Global guidance

- `style_guide.md`
- `gap_filler.md`
- `linkedin_optimizer.md`
- `career_architect.md`

These prompts are intentionally stored as files so the project can grow into richer local-agent or hybrid-agent orchestration later without mixing prompt logic directly into the code path.

## Templates

Available templates in `templates/`:

- `style.tex`
  - balanced default
- `minimal.tex`
  - cleaner, more conservative visual treatment
- `creative.tex`
  - more visual emphasis and color
- `executive.tex`
  - more formal executive-style rendering
- `cover_letter_style.tex`
  - rendered cover-letter layout
- `resume_template.md`
  - markdown resume composition
- `cover_letter_template.md`
  - markdown cover-letter composition

Template selection comes from:

```json
{
  "preferences": {
    "template": "default"
  }
}
```

You can switch this to `minimal`, `creative`, or `executive`.

## Source materials

### `source_materials/identity.json`

Stores:

- full name
- email
- phone
- location
- LinkedIn URL
- GitHub URL
- summary
- target titles
- core strengths
- education
- generation preferences

Example shape:

```json
{
  "full_name": "Your Name",
  "email": "your@email.com",
  "phone": "+1 234 567 8901",
  "location": "City, Country",
  "linkedin": "https://linkedin.com/in/you",
  "github": "https://github.com/you",
  "summary": "Engineer who builds reliable products and AI-enabled tooling.",
  "target_titles": ["Senior Software Engineer", "AI Engineer"],
  "core_strengths": ["Python", "TypeScript", "Distributed Systems"],
  "education": [
    {
      "institution": "Example University",
      "degree": "Bachelor of Technology in Computer Science",
      "location": "Hyderabad, India",
      "date_range": "2017 - 2021",
      "details": ["Coursework: Data Structures, Distributed Systems"]
    }
  ],
  "preferences": {
    "language": "en",
    "resume_style": "modern_builder",
    "tone": "professional",
    "template": "default"
  }
}
```

### `source_materials/resumes/*.md`

Use these to record historical work experience, prior resume bullets, and production evidence you want the system to reuse.

### `source_materials/projects/*.md`

Use these to record case studies and side projects the system can rank into the final resume and application packet.

### `source_materials/master_experience.md`

This file is generated by the pipeline and acts as a consolidated experience lake summary.

## CLI usage

### Main CLI

```bash
python3 scripts/career.py setup
python3 scripts/career.py apply --job-file ./job.md
python3 scripts/career.py build
python3 scripts/career.py list
python3 scripts/career.py status
python3 scripts/career.py stats
python3 scripts/career.py ats
python3 scripts/career.py export
python3 scripts/career.py version save -m "Initial tailored draft"
python3 scripts/career.py version list
python3 scripts/career.py version diff
python3 scripts/career.py batch ./jobs
python3 scripts/career.py batch ./jobs -n
python3 scripts/career.py scrape ./saved-job.html
python3 scripts/career.py scrape https://example.com/job-posting --create
```

### Focused script entry points

```bash
python3 scripts/ats_score.py --json
python3 scripts/export_resume.py all
python3 scripts/export_resume.py tex
python3 scripts/version_tracker.py save -m "v1"
python3 scripts/version_tracker.py list
python3 scripts/version_tracker.py diff
python3 scripts/batch_process.py ./jobs
python3 scripts/job_scraper.py ./job.html
python3 scripts/job_scraper.py https://example.com/job --create
python3 scripts/build_resume.py
python3 scripts/compile_all.py
```

## Quick start

### 1. Move into the project

```bash
cd /Users/mithunreddy/Documents/mithun/AIprojects/career-architect-oss
```

### 2. Update your profile and source materials

Edit:

- `source_materials/identity.json`
- `source_materials/resumes/*.md`
- `source_materials/projects/*.md`

### 3. Build the master experience lake

```bash
python3 scripts/career.py setup
```

### 4. Apply to a job

From a file:

```bash
python3 scripts/career.py apply --job-file ./job.md
```

From the clipboard:

```bash
pbpaste | python3 scripts/career.py apply
```

### 5. Review ATS and exports

```bash
python3 scripts/career.py ats
python3 scripts/career.py build
python3 scripts/export_resume.py all
```

## How ATS scoring works

The ATS scorer compares the generated resume against the parsed job data using:

- exact skill overlap
- extracted keyword overlap
- title alignment
- responsibility-token alignment

It returns:

- overall score
- matched keywords
- missing keywords
- strongest matches
- recommendations

This is not a vendor ATS emulator. It is a practical alignment heuristic for improving resume relevance and vocabulary coverage.

## Batch processing

If you have a folder of job descriptions:

```bash
python3 scripts/batch_process.py ./jobs
```

Dry run:

```bash
python3 scripts/batch_process.py ./jobs -n
```

Accepted job-description file types:

- `.md`
- `.txt`
- `.html`
- `.htm`

## Version tracking

Each application folder can store point-in-time snapshots under `versions/`.

Typical flow:

```bash
python3 scripts/version_tracker.py save -m "Initial draft"
python3 scripts/version_tracker.py save -m "Added stronger platform evidence"
python3 scripts/version_tracker.py diff
```

This helps compare tailoring decisions over time without overwriting your only copy.

## Scraping support

The scraper supports:

- local text files
- local HTML files
- remote HTTP/HTTPS pages

Example:

```bash
python3 scripts/job_scraper.py ./saved-job.html
python3 scripts/job_scraper.py https://example.com/careers/job/123 --create
```

## Streamlit dashboard

The repository includes a lightweight dashboard in `app.py`.

Run:

```bash
streamlit run app.py
```

It shows:

- application counts
- ATS summary stats
- latest application details
- latest resume content

## Optional local AI enhancement

The pipeline works without any model runtime. If you want optional local rewriting for the markdown resume and cover letter, you can enable Ollama:

```bash
export CAREER_ARCHITECT_USE_OLLAMA=1
export CAREER_ARCHITECT_OLLAMA_MODEL=llama3.1
export CAREER_ARCHITECT_OLLAMA_URL=http://localhost:11434/api/generate
```

Notes:

- this is optional
- the main pipeline still works without it
- the factual boundary still comes from your source materials

## Installation and environment

### Python

This project targets Python `>=3.11`.

### Dependencies

The core project intentionally uses the Python standard library only. Optional tools:

- `streamlit` for the dashboard
- `pandoc` for DOCX conversion
- `latexmk` or `pdflatex` for PDF generation

### Optional virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

## Testing

Run:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Current test coverage includes:

- CLI surface
- job parsing
- retrieval ranking
- profile loading
- pipeline generation
- export generation
- batch processing
- version tracking
- ATS scoring

## Makefile shortcuts

```bash
make setup
make build
make build-all
make status
make ats
make test
```

## Current limitations

- PDF and DOCX exports require local tools and are not guaranteed unless `latexmk`, `pdflatex`, or `pandoc` are installed.
- Company-name inference can only be as good as the pasted job description.
- The system is optimized for truthful tailoring, not for inventing missing experience.
- The prompts directory is comprehensive, but not every prompt file is directly invoked at runtime yet; some are present as architectural guidance for future orchestration.

## Why this repo is structured this way

This codebase deliberately separates:

- parsing
- retrieval
- generation
- LaTeX rendering
- exporting
- scoring
- versioning
- prompts
- tests

That separation makes it easier to:

- improve one stage without destabilizing the others
- add richer schemas for resumes and projects
- swap or expand template variants
- plug in local models later
- keep the deterministic pipeline fast and inspectable

## Recommended next improvements

- add richer source-material schemas for achievements, metrics, certifications, and role metadata
- expand the Streamlit dashboard into a full application browser
- add PDF compilation tests in environments with LaTeX installed
- add richer role-specific generation rules for business, healthcare, creative, and academic use cases
- add analytics across all applications and keyword trends

## Summary

Career Architect OSS is a structured, local-first application-material generation system. It is not just a prompt folder and not just a resume template. It is a layered pipeline that:

- ingests your real experience
- parses jobs into structured targets
- ranks your best evidence
- generates role-aligned outputs
- renders a production-grade LaTeX resume
- exports practical ATS-friendly artifacts

All of that runs locally, with zero required API cost.
