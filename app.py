from __future__ import annotations

import json
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from career_architect.paths import load_project_paths  # noqa: E402
from career_architect.pipeline import CareerPipeline  # noqa: E402


# Initialize Pipeline
@st.cache_resource
def get_pipeline() -> CareerPipeline:
    """Initialize and cache the CareerPipeline instance."""
    return CareerPipeline(load_project_paths(PROJECT_ROOT))


pipeline = get_pipeline()

# Page config
st.set_page_config(
    page_title="Career Architect OSS",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def render_sidebar() -> str:
    """Render the sidebar navigation."""
    with st.sidebar:
        st.title("🏗️ Career Architect OSS")
        st.markdown("---")

        page = st.radio(
            "Navigation",
            ["📊 Dashboard", "📝 Applications", "➕ New Application", "📈 Analytics", "⚙️ Settings"],
            label_visibility="collapsed",
        )

        st.markdown("---")
        
        apps = pipeline.list_applications()
        st.metric("Total Applications", len(apps))

        by_status: dict[str, int] = {}
        for app in apps:
            by_status[app.status] = by_status.get(app.status, 0) + 1

        if by_status:
            cols = st.columns(2)
            for i, (status, count) in enumerate(by_status.items()):
                cols[i % 2].metric(status.title(), count)

        return str(page)


def render_dashboard() -> None:
    """Render the main dashboard view."""
    st.header("📊 Dashboard")
    apps = sorted(pipeline.list_applications(), key=lambda x: x.created_at, reverse=True)

    if not apps:
        st.info("No applications yet. Create your first one!")
        return

    st.subheader("Recent Applications")
    for app in apps[:5]:
        with st.container():
            col1, col2, col3, col4 = st.columns([3, 2, 1, 1])

            with col1:
                st.markdown(f"**{app.company}** - {app.role}")

            with col2:
                status_colors = {
                    "draft": "🟡",
                    "applied": "🟢",
                    "interview": "🔵",
                    "rejected": "🔴",
                    "offer": "⭐",
                }
                emoji = status_colors.get(app.status, "⚪")
                st.markdown(f"{emoji} {app.status.title()}")

            with col3:
                app_path = Path(app.folder_path)
                docs = []
                if (app_path / "resume.md").exists():
                    docs.append("📄")
                if (app_path / "cover_letter.md").exists():
                    docs.append("✉️")
                if (app_path / "exports" / "resume.pdf").exists():
                    docs.append("📑")
                st.markdown(" ".join(docs) if docs else "—")

            with col4:
                st.markdown(f"`{app.date_added}`")

            st.markdown("---")


def render_applications() -> None:
    """Render the applications list view."""
    st.header("📝 Applications")
    apps = sorted(pipeline.list_applications(), key=lambda x: x.created_at, reverse=True)

    if not apps:
        st.info("No applications found.")
        return

    col1, col2 = st.columns(2)
    with col1:
        status_filter = st.selectbox(
            "Filter by status",
            ["All", "draft", "applied", "interview", "rejected", "offer"],
        )
    with col2:
        search = st.text_input("Search", placeholder="Company or role...")

    filtered = apps
    if status_filter != "All":
        filtered = [a for a in filtered if a.status == status_filter]
    if search:
        search_lower = search.lower()
        filtered = [
            a for a in filtered 
            if search_lower in a.company.lower() or search_lower in a.role.lower()
        ]

    st.markdown(f"Showing {len(filtered)} of {len(apps)} applications")
    st.markdown("---")

    for app in filtered:
        with st.expander(f"**{app.company}** - {app.role} ({app.status})"):
            app_path = Path(app.folder_path)
            col1, col2 = st.columns(2)

            with col1:
                st.markdown(f"**Date:** {app.date_added}")
                st.markdown(f"**Status:** {app.status}")
                st.markdown(f"**ATS Score:** {app.ats_score}%")

                new_status = st.selectbox(
                    "Update status",
                    ["draft", "applied", "interview", "rejected", "offer"],
                    index=["draft", "applied", "interview", "rejected", "offer"].index(app.status),
                    key=f"status_{app.application_id}",
                )

                if new_status != app.status:
                    if st.button("Save", key=f"save_{app.application_id}"):
                        pipeline.update_application_status(app_path, new_status)
                        st.rerun()

            with col2:
                st.markdown("**Documents:**")
                has_resume = (app_path / "resume.md").exists()
                has_cover = (app_path / "cover_letter.md").exists()
                has_pdf = (app_path / "exports" / "resume.pdf").exists()
                
                st.markdown(f"- Resume: {'✅' if has_resume else '❌'}")
                st.markdown(f"- Cover Letter: {'✅' if has_cover else '❌'}")
                st.markdown(f"- PDF: {'✅' if has_pdf else '❌'}")

            st.markdown("---")
            col1, col2, col3 = st.columns(3)
            with col1:
                if has_resume:
                    resume_content = (app_path / "resume.md").read_text(encoding="utf-8")
                    st.download_button(
                        "📄 Download Resume (MD)",
                        resume_content,
                        file_name=f"resume_{app.company}.md",
                        key=f"dl_res_{app.application_id}",
                    )
            with col2:
                if has_cover:
                    cover_content = (app_path / "cover_letter.md").read_text(encoding="utf-8")
                    st.download_button(
                        "✉️ Download Cover Letter (MD)",
                        cover_content,
                        file_name=f"cover_{app.company}.md",
                        key=f"dl_cov_{app.application_id}",
                    )
            with col3:
                if has_pdf:
                    pdf_data = (app_path / "exports" / "resume.pdf").read_bytes()
                    st.download_button(
                        "📑 Download PDF",
                        pdf_data,
                        file_name=f"resume_{app.company}.pdf",
                        mime="application/pdf",
                        key=f"dl_pdf_{app.application_id}",
                    )


def render_new_application() -> None:
    """Render the new application form."""
    st.header("➕ New Application")
    with st.form("new_application"):
        company = st.text_input("Company Name (Optional)")
        role = st.text_input("Role/Position (Optional)")

        st.markdown("### Job Description")
        job_desc = st.text_area(
            "Paste the job description here",
            height=300,
            placeholder="Copy and paste the full job description...",
        )

        submitted = st.form_submit_button("Create Application")

        if submitted:
            if not job_desc.strip():
                st.error("Job description text is required!")
            else:
                with st.spinner("Generating application materials (this may take a few seconds)..."):
                    try:
                        record = pipeline.create_application(
                            job_text=job_desc,
                            company=company if company else None,
                            role=role if role else None,
                            source_name="dashboard-paste"
                        )
                        st.success(f"Successfully created application for {record.company} - {record.role}!")
                        st.balloons()
                    except Exception as e:
                        st.error(f"Failed to generate application: {e}")


def render_analytics() -> None:
    """Render the analytics view."""
    st.header("📈 Analytics")
    apps = pipeline.list_applications()

    if not apps:
        st.info("No data to display yet.")
        return

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("By Status")
        by_status: dict[str, int] = {}
        for app in apps:
            by_status[app.status] = by_status.get(app.status, 0) + 1

        for status, count in sorted(by_status.items()):
            st.progress(count / len(apps), text=f"{status}: {count}")

    with col2:
        st.subheader("Document Completion")
        has_resume = sum(1 for a in apps if (Path(a.folder_path) / "resume.md").exists())
        has_cover = sum(1 for a in apps if (Path(a.folder_path) / "cover_letter.md").exists())
        has_pdf = sum(1 for a in apps if (Path(a.folder_path) / "exports" / "resume.pdf").exists())

        st.metric("With Resume", f"{has_resume}/{len(apps)}")
        st.metric("With Cover Letter", f"{has_cover}/{len(apps)}")
        st.metric("With PDF", f"{has_pdf}/{len(apps)}")

    st.subheader("Applications Over Time")
    by_month: dict[str, int] = {}
    for app in apps:
        if app.date_added and len(app.date_added) >= 7:
            month = app.date_added[:7]
            by_month[month] = by_month.get(month, 0) + 1

    if by_month:
        months = sorted(by_month.keys())
        counts = [by_month[m] for m in months]
        st.bar_chart(dict(zip(months, counts, strict=False)))


def render_settings() -> None:
    """Render the settings view."""
    st.header("⚙️ Settings")
    st.subheader("Identity Profile")
    
    identity_path = PROJECT_ROOT / "source_materials" / "identity.json"
    if not identity_path.exists():
        st.warning("No identity.json found in source_materials/")
        return

    identity = json.loads(identity_path.read_text(encoding="utf-8"))

    with st.form("identity_form"):
        name = st.text_input("Full Name", value=identity.get("full_name", ""))
        email = st.text_input("Email", value=identity.get("email", ""))
        phone = st.text_input("Phone", value=identity.get("phone", ""))
        location = st.text_input("Location", value=identity.get("location", ""))
        linkedin = st.text_input("LinkedIn", value=identity.get("linkedin", ""))
        github = st.text_input("GitHub", value=identity.get("github", ""))
        summary = st.text_area("Summary", value=identity.get("summary", ""), height=100)

        if st.form_submit_button("Save Profile"):
            identity.update(
                {
                    "full_name": name,
                    "email": email,
                    "phone": phone,
                    "location": location,
                    "linkedin": linkedin,
                    "github": github,
                    "summary": summary,
                }
            )
            identity_path.write_text(json.dumps(identity, indent=2, ensure_ascii=False))
            st.success("Profile saved!")
            # Note: A real implementation might want to call pipeline.setup() to rebuild the master experience.
            with st.spinner("Rebuilding master experience..."):
                pipeline.setup()
            st.rerun()


def main() -> None:
    """Main application entry point."""
    page = render_sidebar()

    if page == "📊 Dashboard":
        render_dashboard()
    elif page == "📝 Applications":
        render_applications()
    elif page == "➕ New Application":
        render_new_application()
    elif page == "📈 Analytics":
        render_analytics()
    elif page == "⚙️ Settings":
        render_settings()


if __name__ == "__main__":
    main()
