
import json
import uuid
from pathlib import Path
import streamlit as st
from langgraph.types import Command

from app.graph.workflow import build_graph


st.set_page_config(
    page_title="TalentScope AI | Market Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 3rem;
        max-width: 1450px;
    }

    [data-testid="stSidebar"] {
        border-right: 1px solid rgba(128,128,128,0.2);
    }

    .hero {
        padding: 28px;
        border-radius: 18px;
        background: linear-gradient(120deg, #10213d, #174a78);
        color: white;
        margin-bottom: 25px;
    }

    .hero h1 {
        color: white;
        font-size: 34px;
        margin-bottom: 8px;
    }

    .hero p {
        color: #d5e5f7;
        font-size: 15px;
        margin-bottom: 0;
    }

    .section-label {
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 1.3px;
        color: #6b91c5;
        text-transform: uppercase;
    }

    div[data-testid="stMetric"] {
        background: var(--secondary-background-color);
        border: 1px solid rgba(128,128,128,0.18);
        padding: 16px;
        border-radius: 12px;
    }

    .status-card {
        padding: 16px;
        border-radius: 12px;
        background: var(--secondary-background-color);
        border: 1px solid rgba(128,128,128,0.18);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_graph():
    return build_graph()


graph = get_graph()


if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

if "graph_config" not in st.session_state:
    st.session_state.graph_config = {
        "configurable": {
            "thread_id": st.session_state.thread_id
        }
    }

if "workflow_result" not in st.session_state:
    st.session_state.workflow_result = None

if "original_input" not in st.session_state:
    st.session_state.original_input = {}

if "pending_questions" not in st.session_state:
    st.session_state.pending_questions = []

if "pending_fields" not in st.session_state:
    st.session_state.pending_fields = []

if "workflow_paused" not in st.session_state:
    st.session_state.workflow_paused = False

if "search_started" not in st.session_state:
    st.session_state.search_started = False


def extract_clarification(result):
    questions = result.get("clarification_questions", [])
    fields = result.get("clarification_fields", [])

    interrupts = result.get("__interrupt__", [])

    if interrupts:
        interrupt_value = interrupts[0].value

        if isinstance(interrupt_value, dict):
            questions = interrupt_value.get("questions", questions)
            fields = interrupt_value.get("fields", fields)

        elif isinstance(interrupt_value, list):
            questions = interrupt_value

        elif isinstance(interrupt_value, str):
            questions = [interrupt_value]

    return questions, fields


def reset_workflow():
    st.session_state.thread_id = str(uuid.uuid4())

    st.session_state.graph_config = {
        "configurable": {
            "thread_id": st.session_state.thread_id
        }
    }

    st.session_state.workflow_result = None
    st.session_state.original_input = {}
    st.session_state.pending_questions = []
    st.session_state.pending_fields = []
    st.session_state.workflow_paused = False
    st.session_state.search_started = False



def save_assessment_sample(result, sample_type, original_input):
    output_dir = (
        Path(__file__).resolve().parent.parent
        / "samples"
        / sample_type
    )

    report = result.get("market_brief", {})
    markdown_report = result.get("markdown_report", "")

    analysis = result.get("analysis_results", {})
    total_postings = analysis.get("job_demand", {}).get(
        "total_postings", 0
    )

    if not report or not markdown_report or total_postings <= 0:
        raise ValueError(
            "A completed market report with job postings is required."
        )

    clarification_data = {
        "required": bool(result.get("clarification_answers")),
        "questions": result.get("clarification_questions", []),
        "fields": result.get("clarification_fields", []),
        "answers": result.get("clarification_answers", {}),
    }

    output_dir.mkdir(parents=True, exist_ok=True)

    files = {
        "input.json": original_input,
        "clarification.json": clarification_data,
        "market_report.json": report,
    }

    for filename, content in files.items():
        (output_dir / filename).write_text(
            json.dumps(content, indent=4, ensure_ascii=False),
            encoding="utf-8",
        )

    (output_dir / "market_report.md").write_text(
        markdown_report,
        encoding="utf-8",
    )

    return output_dir


def display_market_results(result):
    analysis = result.get("analysis_results", {})
    report = result.get("market_brief", {})

    if not analysis and not report:
        st.warning(
            "No market report is available. "
            "Check the search results and execution notes."
        )
        return

    demand = analysis.get("job_demand", {})
    salary = analysis.get("salary_analysis", {})
    recency = analysis.get("recency", {})

    st.markdown("### Market Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Job Postings",
        demand.get("total_postings", 0)
    )

    col2.metric(
        "Employers",
        demand.get("total_employers", 0)
    )

    median_salary = salary.get("median_salary")

    col3.metric(
        "Median Salary",
        f"₹{median_salary:,.0f}" if median_salary is not None else "N/A"
    )

    col4.metric(
        "Last 30 Days",
        recency.get("jobs_last_30_days", 0)
    )

    st.divider()

    employer_data = analysis.get(
        "employer_activity", {}
    ).get("top_employers", [])

    skill_data = analysis.get(
        "skill_demand", {}
    ).get("top_skills", [])

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("### Employer Activity")

        if employer_data:
            st.bar_chart({
                item["company"]: item["posting_count"]
                for item in employer_data
            })
        else:
            st.info("No employer data available.")

    with chart_col2:
        st.markdown("### In-Demand Skills")

        if skill_data:
            st.bar_chart({
                item["skill"]: item["posting_count"]
                for item in skill_data[:10]
            })
        else:
            st.info("No skill data available.")

    st.divider()

    st.markdown("### Salary Intelligence")

    salary_col1, salary_col2, salary_col3 = st.columns(3)

    salary_col1.metric(
        "Minimum Salary",
        f"₹{salary['minimum_salary']:,.0f}"
        if salary.get("minimum_salary") is not None
        else "N/A"
    )

    salary_col2.metric(
        "Maximum Salary",
        f"₹{salary['maximum_salary']:,.0f}"
        if salary.get("maximum_salary") is not None
        else "N/A"
    )

    salary_col3.metric(
        "Salary Disclosure",
        f"{salary.get('salary_disclosure_percentage', 0)}%"
    )

    st.caption(
        "Salary values use the currency and pay-period metadata "
        "returned by the analysis. An unspecified pay period "
        "must not be interpreted as annual or monthly."
    )

    st.divider()

    if report:
        st.markdown("## AI Market Intelligence Report")

        st.markdown("### Executive Summary")
        st.write(report.get("summary", "No summary available."))

        outlook = report.get("hiring_outlook", {})

        st.markdown("### Hiring Outlook")
        st.info(
            f"**{outlook.get('status', 'Unavailable')}** — "
            f"{outlook.get('reason', '')}"
        )

        recommendations = report.get("recommendations", {})

        rec_col1, rec_col2 = st.columns(2)

        with rec_col1:
            st.markdown("### Recommended Job Titles")

            for title in recommendations.get(
                "recommended_job_titles", []
            ):
                st.markdown(f"- {title}")

        with rec_col2:
            st.markdown("### Recommended Skills")

            for skill in recommendations.get("top_skills", []):
                st.markdown(f"- {skill}")

        st.markdown("### Salary Guidance")
        st.write(
            recommendations.get(
                "salary_guidance",
                "Salary guidance unavailable."
            )
        )

        st.markdown("### Market Insights")

        for item in report.get("insights", []):
            with st.expander(item.get("insight", "Market insight")):
                st.write(
                    f"Confidence: {item.get('confidence', 'N/A')}"
                )
                st.write(
                    f"Supporting postings: {item.get('posting_count', 0)}"
                )

    markdown_report = result.get("markdown_report", "")

    
    if report or markdown_report:
        st.divider()
        st.markdown("### Export Your Report")

        input_data = {
            "role": result.get("role"),
            "location": result.get("location"),
            "seniority": result.get("seniority"),
            "work_mode": result.get("work_mode"),
            "currency": result.get("currency"),
            "target_postings": result.get("target_postings"),
        }

        clarification_data = {
            "required": bool(result.get("clarification_answers")),
            "questions": result.get("clarification_questions", []),
            "fields": result.get("clarification_fields", []),
            "answers": result.get("clarification_answers", {}),
        }


        download_col1, download_col2 = st.columns(2)

        with download_col1:
            st.download_button(
                "Download Input JSON",
                data=json.dumps(input_data, indent=4, ensure_ascii=False),
                file_name="input.json",
                mime="application/json",
                use_container_width=True,
            )

            if report:

                st.download_button(
                    "Download JSON Report",
                    data=json.dumps(
                        report,
                        indent=4,
                        ensure_ascii=False
                    ),
                    file_name="talentscope_market_report.json",
                    mime="application/json",
                    use_container_width=True,
                )

        with download_col2:
            st.download_button(
                "Download Clarification JSON",
                data=json.dumps(clarification_data, indent=4, ensure_ascii=False),
                file_name="clarification.json",
                mime="application/json",
                use_container_width=True,
            )

            if markdown_report:
                st.download_button(
                    "Download Markdown Report",
                    data=markdown_report,
                    file_name="talentscope_market_report.md",
                    mime="text/markdown", 
                    use_container_width=True,
                )

        st.divider()
        st.markdown("### Assessment Sample")
        sample_type = st.selectbox(
            "Choose sample type",
            ["clear_request", "ambiguous_request"],
        )

        if st.button(
            "Save Assessment Sample",
            type="primary",
            use_container_width=True,
        ):
            try:
                saved_path = save_assessment_sample(
                    result,
                    sample_type,
                    st.session_state.original_input,
                )
                st.success(f"Assessment sample saved to: {saved_path}")
            except Exception as error:
                st.error(f"Unable to save assessment sample: {error}")

            

    with st.expander("View Execution Notes"):
        for note in result.get("run_notes", []):
            st.write(f"• {note}")

        for error in result.get("errors", []):
            st.error(error)


with st.sidebar:
    st.markdown("## 📊 TalentScope AI")
    st.caption("Talent Market Intelligence Platform")

    st.divider()

    page = st.radio(
        "NAVIGATION",
        [
            "Market Analysis",
            "About TalentScope",
        ],
    )

    st.divider()

    st.markdown("### Workflow Status")

    if st.session_state.workflow_paused:
        st.warning("Waiting for your input")

    elif st.session_state.workflow_result:
        st.success("Analysis completed")

    elif st.session_state.search_started:
        st.info("Workflow running")

    else:
        st.caption("Ready for a new analysis")

    st.divider()

    if st.button("＋ New Analysis", use_container_width=True):
        reset_workflow()
        st.rerun()

    st.caption("Powered by LangGraph · Gemini · Adzuna")


if page == "About TalentScope":
    st.title("About TalentScope AI")

    st.write(
        """
        TalentScope AI is an AI-powered talent market intelligence
        platform designed to analyze real job postings.

        It uses a LangGraph workflow to collect, process and analyze
        recruitment market information.
        """
    )

    st.markdown("### Core Capabilities")

    st.markdown(
        """
        - Real-time job discovery through Adzuna.
        - Intelligent search expansion.
        - Duplicate job removal.
        - Employer and skill-demand analysis.
        - Salary benchmarking.
        - Gemini-powered market insights.
        - Human-in-the-loop clarification.
        - Structured JSON and Markdown reports.
        """
    )

else:
    st.markdown(
        """
        <div class="hero">
            <div class="section-label">
                AI-Powered Recruitment Intelligence
            </div>
            <h1>Talent Market Intelligence</h1>
            <p>
                Understand hiring demand, salary trends, employer activity
                and the skills shaping today's job market.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("## Configure Your Market Search")

    st.caption(
        "Enter your hiring requirements to begin an AI-powered "
        "market analysis."
    )

    with st.form("market_search_form"):
        col1, col2 = st.columns(2)

        with col1:
            role = st.text_input(
                "Job Role *",
                placeholder="e.g. Data Scientist",
            )

            location = st.text_input(
                "Location *",
                placeholder="e.g. Bengaluru",
            )

            seniority = st.selectbox(
                "Seniority Level",
                [
                    "Entry-level",
                    "Mid-level",
                    "Senior-level",
                ],
            )

        with col2:
            work_mode = st.selectbox(
                "Work Mode",
                [
                    "Any",
                    "Remote",
                    "Hybrid",
                    "On-site",
                ],
            )

            currency = st.selectbox(
                "Currency",
                ["INR", "USD", "EUR", "GBP"],
            )

            target_postings = st.number_input(
                "Target Job Postings",
                min_value=1,
                max_value=200,
                value=50,
                step=5,
            )

        st.caption(
            "* Required fields. Salary is analyzed from retrieved "
            "job postings; no expected salary is requested."
        )

        submitted = st.form_submit_button(
            " Generate Market Report",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        if not role.strip() or not location.strip():
            st.error("Please enter both Job Role and Location.")

        else:
            reset_workflow()

            initial_state = {
                "role": role.strip(),
                "location": location.strip(),
                "seniority": seniority,
                "work_mode": work_mode,
                "currency": currency,
                "target_postings": int(target_postings),
            }
            st.session_state.original_input = initial_state.copy()
            st.session_state.search_started = True

            try:
                with st.spinner(
                    "TalentScope AI is analyzing the job market..."
                ):
                    result = graph.invoke(
                        initial_state,
                        config=st.session_state.graph_config,
                    )

                st.session_state.workflow_result = result
                questions, fields = extract_clarification(result)

                if result.get("__interrupt__"):
                    st.session_state.workflow_paused = True
                    st.session_state.pending_questions = questions
                    st.session_state.pending_fields = fields

                else:
                    st.session_state.workflow_paused = False


            except Exception as error:
                st.session_state.search_started = False
                st.error(f"Workflow execution failed: {error}")

    if st.session_state.workflow_paused:
        st.divider()

        st.markdown("## Additional Information Required")

        st.warning(
            "The AI agent needs a little more information "
            "before continuing the market search."
        )

        questions = st.session_state.pending_questions
        fields = st.session_state.pending_fields

        if not questions or len(questions) != len(fields):
            st.error("Clarification questions and fields are missing or mismatched.")


        else:
            with st.form("clarification_form"):
                answers = {}

                for index, (question, field) in enumerate(zip(questions, fields)):
                    

                    answer = st.text_input(
                        str(question),
                        key=f"clarification_{index}",
                    )

                    answers[field] = answer

                resume_clicked = st.form_submit_button(
                    "Submit Answers & Continue",
                    type="primary",
                    use_container_width=True,
                )

            if resume_clicked:
                try:
                    if any(not str(value).strip() for value in answers.values()):
                        st.error("Please answer all clarification questions.")
                    else:

                        with st.spinner("Resuming the AI market analysis..."):
                            result = graph.invoke(
                                Command(resume=answers),
                                config=st.session_state.graph_config,
                            )

                        st.session_state.workflow_result = result

                        if result.get("__interrupt__"):
                            questions, fields = extract_clarification(result)

                            st.session_state.workflow_paused = True
                            st.session_state.pending_questions = questions
                            st.session_state.pending_fields = fields

                        else:
                            st.session_state.workflow_paused = False
                            st.session_state.pending_questions = []
                            st.session_state.pending_fields = []

                        st.rerun()
                    

                except Exception as error:
                    st.error(f"Unable to resume workflow: {error}")

    result = st.session_state.workflow_result

    if result and not st.session_state.workflow_paused:
        st.divider()
        st.markdown("## Market Analysis Results")
        display_market_results(result)
