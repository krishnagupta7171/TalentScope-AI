# 🎯 TalentScope AI — Talent Market Scout Agent

> **An AI-powered talent market research agent that transforms hiring requirements into actionable market intelligence using job-posting analysis, adaptive search expansion, and human-in-the-loop orchestration.**

TalentScope AI automates the process of researching the talent market for a given job role and location. It retrieves real job postings through the Adzuna API, analyzes hiring demand, salary trends, employer activity, and required skills, and generates structured market intelligence reports.

Built using **LangGraph, LangChain, Google Gemini, Streamlit, and Pydantic**, TalentScope AI follows a state-driven workflow with conditional routing rather than a simple linear LLM pipeline.

When hiring requirements are incomplete or ambiguous, the agent pauses execution, asks the user for clarification, and resumes the workflow using LangGraph's human-in-the-loop capabilities.

---

## ✨ Highlights

| Capability | Description |
|---|---|
| 📝 **Intelligent Request Intake** | Collects job role, location, seniority, work mode, currency, and target postings |
| 🧠 **Role Validation** | Uses Gemini to identify vague or ambiguous job titles |
| 👤 **Human-in-the-Loop** | Pauses execution using LangGraph `interrupt()` and resumes with `Command(resume=...)` |
| 🔎 **AI Search Planning** | Generates relevant alternative job titles to expand job discovery |
| 🌐 **Real Job Data** | Retrieves actual job postings through the Adzuna API |
| 🔄 **Adaptive Search Expansion** | Broadens searches when collected postings are below the target, with a maximum of two expansions |
| 🧹 **Job Deduplication** | Removes duplicate job postings |
| 📊 **Market Intelligence** | Analyzes demand, salary information, employers, posting recency, and skills |
| 🛡️ **Structured Reporting** | Uses Pydantic models to validate the final market report |
| 📄 **Report Export** | Generates downloadable JSON and Markdown reports |
| 💻 **Interactive Interface** | Streamlit-based interface for submitting requests and viewing reports |

---

# 🏗️ Architecture

TalentScope AI is built as a **state-driven conditional graph workflow** using LangGraph.

Instead of executing every operation in a fixed sequence, the system makes routing decisions based on the hiring request, collected job postings, and search progress.

## 🔄 LangGraph Workflow

```mermaid
flowchart TD
    A([User Hiring Request]) --> B[Intake Node]
    B --> C[Clarification Node]

    C --> D{Request Clear?}

    D -->|No| E[Human Clarification Node]
    E --> F[/interrupt: Ask User/]
    F -->|Command resume| C

    D -->|Yes| G[Search Planning Node]

    G --> H[Generate Alternative Job Titles]
    H --> I[Fetch Jobs - Adzuna API]

    I --> J[Deduplicate Jobs]
    J --> K{Target Postings Reached?}

    K -->|No, expansions available| L[Expand Search]
    L --> I

    K -->|Yes or Expansion Limit Reached| M[Market Analysis]

    M --> N[Report Generation]
    N --> O[Pydantic Validation]
    O --> P([Final Market Report])
```

## 🔍 Workflow Explanation

### 1. Intake Node

Receives the hiring requirements from the user:

- Job role
- Location
- Seniority
- Work mode
- Currency
- Target number of job postings

The information is stored in the shared LangGraph state.

### 2. Clarification Node

Checks whether the request contains all required information.

It also uses Gemini to validate job-role specificity.

For example:

- `Engineer` → Ambiguous
- `Developer` → Ambiguous
- `Data Scientist` → Sufficiently specific
- `Backend Developer` → Sufficiently specific

If information is missing or the role is ambiguous, the workflow routes to human clarification.

### 3. Human-in-the-Loop

TalentScope AI uses LangGraph's interruption and resumption mechanism.

```text
Hiring Request
      |
      v
Clarification Node
      |
      v
Request Incomplete?
      |
      v
Human Clarification
      |
      v
interrupt()
      |
      v
User Provides Answers
      |
      v
Command(resume=answers)
      |
      v
Clarification Node
      |
      v
Continue Workflow
```

The workflow does not discard its execution state while waiting for the user.

A checkpointer maintains the workflow state, allowing execution to resume after clarification.

### 4. Search Planning Node

Once the request is validated, Gemini generates two relevant alternative job titles.

For example:

Original role: `Data Scientist`

Possible alternatives:

- Machine Learning Engineer
- AI Engineer

The search plan contains:

- Role and location
- Seniority and work mode
- Currency
- Target postings
- Posting recency window
- Current search query
- Alternative search queries

### 5. Job Fetching Node

Retrieves job postings through the Adzuna Jobs API.

The Adzuna integration is exposed as a LangChain tool, allowing the workflow to fetch real job-market data.

### 6. Deduplication Node

Removes duplicate job postings before analysis to avoid counting the same opportunity multiple times.

### 7. Adaptive Search Expansion

The system checks whether the number of unique postings meets the requested target.

If fewer postings are available, it selects the next alternative query and fetches additional results.

Search expansion is limited to a maximum of two attempts to prevent uncontrolled searching.

### 8. Market Analysis Node

Analyzes the collected job postings to extract market-level insights.

The analysis covers:

- Total job postings
- Employer distribution
- Recent job posting activity
- Salary availability and distribution
- Median salary and salary ranges
- Frequently requested technical skills

### 9. Report Generation Node

Generates the final report using structured Pydantic output validation.

The report includes a market summary, insights, recommendations, hiring outlook, and execution notes.

---

# 📊 Market Intelligence & Reporting

TalentScope AI converts raw job postings into actionable hiring insights.

## 1. Job Demand Analysis

Identifies:

- Total unique job postings collected
- Employer distribution
- Recent posting activity
- Market demand signals

## 2. Salary Analysis

Analyzes available compensation information, including:

- Minimum and maximum salary
- Median salary
- Middle 50% salary range
- Percentage of postings disclosing salary
- Salary currency and compensation-period information where available

Missing salary information is not treated as zero, and unspecified compensation periods should not be assumed.

## 3. Skills Analysis

Identifies frequently requested skills across job postings.

The analysis helps recruiters understand which technical and professional skills are most commonly demanded for the selected role.

## 4. Hiring Outlook

The final report classifies the hiring market into one of three categories:

| Status | Meaning |
|---|---|
| **Favourable** | Market signals indicate relatively favourable hiring conditions |
| **Competitive** | Hiring demand and talent availability indicate competition |
| **Hard to fill** | Market signals suggest potential difficulty finding suitable talent |

Each classification includes a supporting reason.

---

# 🛡️ Structured Output Validation

TalentScope AI uses **Pydantic v2** to validate the final market report.

The report schema contains:

| Field | Description |
|---|---|
| `summary` | Concise market summary |
| `insights` | Key findings with confidence levels and posting counts |
| `recommendations` | Suggested job titles, salary guidance, and top skills |
| `hiring_outlook` | Favourable, Competitive, or Hard to fill |
| `run_notes` | Execution notes and relevant limitations |

The structured output helps maintain a consistent report format rather than relying entirely on unrestricted LLM-generated text.

---

# 💻 Tech Stack

| Layer | Technology |
|---|---|
| **Programming Language** | Python |
| **Agent Orchestration** | LangGraph |
| **LLM Framework** | LangChain |
| **LLM Inference** | Google Gemini 2.5 Flash |
| **Job Data Provider** | Adzuna Jobs API |
| **Tool Integration** | LangChain Tools |
| **Structured Validation** | Pydantic v2 |
| **Frontend** | Streamlit |
| **Workflow Checkpointing** | LangGraph InMemorySaver |
| **Testing** | Pytest |
| **Environment Management** | Python Virtual Environment |

---

# 🚀 Getting Started

## Prerequisites

- Python 3.10+
- Google Gemini API key
- Adzuna API App ID
- Adzuna API App Key

## 1. Clone the Repository

```bash
git clone https://github.com/krishnagupta7171/TalentScope-AI.git
cd TalentScope-AI
```

## 2. Create a Virtual Environment

### Windows

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### macOS / Linux

```bash
python -m venv .venv
source .venv/bin/activate
```

## 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

## 4. Configure Environment Variables

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_api_key
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
```

Obtain the required credentials from:

- [Google AI Studio](https://aistudio.google.com/)
- [Adzuna Developer API](https://developer.adzuna.com/)

> ⚠️ Never commit your `.env` file or expose API credentials publicly.

## 5. Run the Application

```bash
python -m streamlit run app/ui.py
```

Open the local Streamlit URL:

```text
http://localhost:8501
```

Enter hiring requirements, submit your request, answer clarification questions if prompted, and generate the market intelligence report.

---

# 📁 Project Structure

```text
TalentScope-AI/
│
├── app/
│   ├── graph/
│   │   ├── __init__.py
│   │   ├── state.py
│   │   ├── nodes.py
│   │   └── workflow.py
│   │
│   ├── prompts/
│   │   └── __init__.py
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── market_report.py
│   │   └── role_validation.py
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   └── skill_extractor.py
│   │
│   ├── tools/
│   │   ├── __init__.py
│   │   └── adzuna_tool.py
│   │
│   └── ui.py
│
├── samples/
│   ├── clear_request/
│   │   ├── input.json
│   │   ├── clarification.json
│   │   ├── market_report.json
│   │   └── market_report.md
│   │
│   └── ambiguous_request/
│       ├── input.json
│       ├── clarification.json
│       ├── market_report.json
│       └── market_report.md
│
├── tests/
│   ├── test_adzuna_client.py
│   ├── test_human_clarification.py
│   └── test_workflow.py
│
├── adzuna_client.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Module Overview

| Module | Responsibility |
|---|---|
| `app/graph/state.py` | Defines the shared typed LangGraph state |
| `app/graph/nodes.py` | Implements intake, clarification, search, fetching, analysis, and reporting nodes |
| `app/graph/workflow.py` | Defines graph structure, conditional routing, and checkpointing |
| `app/schemas/market_report.py` | Defines the Pydantic market report schema |
| `app/schemas/role_validation.py` | Defines structured job-role validation output |
| `app/tools/adzuna_tool.py` | Exposes Adzuna job search as a LangChain tool |
| `app/services/skill_extractor.py` | Extracts skills from job-posting data |
| `app/ui.py` | Implements the Streamlit application |
| `adzuna_client.py` | Handles Adzuna API requests and job-data normalization |
| `tests/` | Contains API, clarification, and workflow tests |
| `samples/` | Stores generated assessment scenarios and reports |

---

# 🧪 Testing

TalentScope AI uses Pytest for automated testing.

Run the complete test suite:

```bash
python -m pytest tests/ -v
```

Run individual test modules:

```bash
python -m pytest tests/test_adzuna_client.py -v

python -m pytest tests/test_human_clarification.py -v

python -m pytest tests/test_workflow.py -v
```

The tests cover:

- Adzuna API error handling
- Rate-limit and timeout handling
- Missing API credentials
- Human clarification pause and resume
- Workflow routing
- Search expansion decisions

Some full-workflow tests may require external-service mocking or separate integration testing.

---

# 📂 Sample Scenarios

The repository includes two sample hiring scenarios.

## 1. Clear Request

Demonstrates a hiring request with sufficiently specific requirements.

| Field | Example |
|---|---|
| Role | Data Analyst |
| Location | Bangalore |
| Seniority | Entry-level |
| Work Mode | Any |
| Currency | INR |
| Target Postings | 10 |

The workflow proceeds to search planning without requiring clarification.

## 2. Ambiguous Request

Demonstrates how the agent handles an unclear job title.

Example:

```text
Role: Engineer
Location: Bangalore
```

The system detects that the role needs more specificity, pauses the workflow, and asks the user to clarify the intended occupation.

After receiving the answer, the workflow resumes and continues with job-market research.

Both scenarios include the input, clarification record, JSON report, and Markdown report in the `samples/` directory.

---

# 🔁 Adaptive Search vs. Fixed Job Search

A basic job-search system often follows:

```text
Hiring Requirements
        |
        v
Search Jobs
        |
        v
Return Results
```

TalentScope AI introduces adaptive search expansion:

```text
Hiring Requirements
        |
        v
Search Planning
        |
        v
Fetch Job Postings
        |
        v
Deduplicate Results
        |
        v
Target Reached?
      /   \
    Yes    No
     |      |
     |      v
     |  Expand Search
     |      |
     |      v
     |  Fetch More Jobs
     |      |
     └──────┘
        |
        v
  Market Analysis
        |
        v
  Final Report
```

This allows the system to broaden job discovery when the initial search does not provide enough unique postings.

---

# 💾 State Management

TalentScope AI uses LangGraph state and checkpointing to manage workflow execution.

The shared state carries information such as:

- Hiring requirements
- Clarification questions and answers
- Search plan
- Job postings
- Search expansion progress
- Deduplicated postings
- Market analysis results
- Final report

The LangGraph `InMemorySaver` checkpointer supports pause-and-resume execution during human clarification.

---

# 🎯 Project Objective

TalentScope AI aims to make talent market research more automated, structured, and actionable.

The core workflow is:

> **Understand → Clarify → Plan → Search → Deduplicate → Analyze → Report**

Instead of returning a simple list of job postings, the agent transforms job-market data into insights that can support recruitment planning and hiring decisions.

---

# 🔐 Security Notes

- Store API credentials in environment variables.
- Keep `.env` excluded from Git.
- Never expose API keys in source code, screenshots, or logs.
- Use `.env.example` as a template without real credentials.

---

# 🚧 Future Improvements

- **Multi-Provider Job Search:** Integrate additional job data providers to improve market coverage.
- **Advanced Salary Normalization:** Improve normalization across currencies and hourly, monthly, and annual compensation periods.
- **Parallel Analysis:** Use LangGraph parallel execution for faster processing of large posting datasets.
- **Persistent Checkpointing:** Add database-backed checkpoint storage for long-running workflows.
- **Market Forecasting:** Introduce time-series analysis to identify changes in hiring demand.
- **Cloud Deployment:** Deploy the application for production use with scalable infrastructure.
- **Expanded Testing:** Add more mocked workflow tests and end-to-end integration tests.

---

## 👨‍💻 Author

**Krishna Gupta**

B.Tech — Computer Science and Engineering

- GitHub: [krishnagupta7171](https://github.com/krishnagupta7171)
- Project Repository: [TalentScope AI](https://github.com/krishnagupta7171/TalentScope-AI)

---

*Built with LangGraph, LangChain, and Google Gemini to bring adaptive AI-powered talent market research into a single workflow.*