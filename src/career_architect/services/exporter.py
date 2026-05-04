from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from career_architect.models import ExportArtifacts, IdentityProfile
from career_architect.text import markdown_to_text


class Exporter:
    """Exporter class."""
    def export_resume(
        self,
        application_dir: Path,
        identity: IdentityProfile,
        resume_markdown: str,
        resume_tex: str,
    ) -> ExportArtifacts:
        """Execute export_resume."""
        export_dir = application_dir / "exports"
        export_dir.mkdir(exist_ok=True)
        txt_path = export_dir / "resume.txt"
        html_path = export_dir / "resume.html"
        json_path = export_dir / "resume.json"
        tex_path = application_dir / "resume.tex"
        txt_path.write_text(markdown_to_text(resume_markdown) + "\n", encoding="utf-8")
        html_path.write_text(self._markdown_to_html(resume_markdown), encoding="utf-8")
        tex_path.write_text(resume_tex, encoding="utf-8")
        json_payload = {
            "basics": {
                "name": identity.full_name,
                "email": identity.email,
                "phone": identity.phone,
                "location": identity.location,
                "profiles": [
                    {"network": "LinkedIn", "url": identity.linkedin},
                    {"network": "GitHub", "url": identity.github},
                ],
                "summary": identity.summary,
            },
            "resume_text": markdown_to_text(resume_markdown),
        }
        json_path.write_text(json.dumps(json_payload, indent=2), encoding="utf-8")
        pdf_path = self._compile_latex(tex_path, export_dir / "resume.pdf")
        docx_path = self._convert_with_pandoc(application_dir / "resume.md", export_dir / "resume.docx")
        return ExportArtifacts(
            txt_path=str(txt_path),
            json_path=str(json_path),
            html_path=str(html_path),
            tex_path=str(tex_path),
            pdf_path=str(pdf_path) if pdf_path is not None else None,
            docx_path=str(docx_path) if docx_path is not None else None,
        )

    def _markdown_to_html(self, markdown: str) -> str:
        """Execute _markdown_to_html."""
        paragraphs = [chunk.strip() for chunk in markdown.split("\n\n") if chunk.strip()]
        html_chunks = ["<html><body>"]
        for paragraph in paragraphs:
            if paragraph.startswith("# "):
                html_chunks.append(f"<h1>{paragraph[2:]}</h1>")
            elif paragraph.startswith("## "):
                html_chunks.append(f"<h2>{paragraph[3:]}</h2>")
            elif paragraph.startswith("- "):
                items = [line[2:] for line in paragraph.splitlines() if line.startswith("- ")]
                html_chunks.append("<ul>")
                html_chunks.extend([f"<li>{item}</li>" for item in items])
                html_chunks.append("</ul>")
            else:
                html_chunks.append(f"<p>{paragraph}</p>")
        html_chunks.append("</body></html>")
        return "\n".join(html_chunks)

    def _convert_with_pandoc(self, input_path: Path, output_path: Path) -> Path | None:
        """Execute _convert_with_pandoc."""
        if shutil.which("pandoc") is None:
            return None
        try:
            subprocess.run(
                ["pandoc", str(input_path), "-o", str(output_path)],
                check=True,
                capture_output=True,
                text=True,
            )
            return output_path
        except (subprocess.CalledProcessError, OSError):
            return None

    def _compile_latex(self, tex_path: Path, output_path: Path) -> Path | None:
        """Execute _compile_latex."""
        latexmk = shutil.which("latexmk")
        pdflatex = shutil.which("pdflatex")
        if latexmk is None and pdflatex is None:
            return None
        workdir = output_path.parent
        output_name = output_path.name
        try:
            if latexmk is not None:
                subprocess.run(
                    [
                        latexmk,
                        "-pdf",
                        "-interaction=nonstopmode",
                        "-halt-on-error",
                        f"-jobname={output_path.stem}",
                        str(tex_path),
                    ],
                    cwd=workdir,
                    check=True,
                    capture_output=True,
                    text=True,
                    env=self._latex_env(workdir),
                )
            else:
                assert pdflatex is not None
                subprocess.run(
                    [
                        pdflatex,
                        "-interaction=nonstopmode",
                        "-halt-on-error",
                        f"-jobname={output_path.stem}",
                        str(tex_path),
                    ],
                    cwd=workdir,
                    check=True,
                    capture_output=True,
                    text=True,
                    env=self._latex_env(workdir),
                )
            return workdir / output_name if (workdir / output_name).exists() else None
        except (subprocess.CalledProcessError, OSError):
            return None

    def _latex_env(self, workdir: Path) -> dict[str, str]:
        """Execute _latex_env."""
        env = os.environ.copy()
        env["TEXMFOUTPUT"] = str(workdir)
        return env
