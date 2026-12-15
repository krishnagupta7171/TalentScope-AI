
from typing import Any, TypedDict


class TalentMarketState(TypedDict, total=False):

# - It stores all the information used by different LangGraph nodes.
# - Each node reads the data it needs from this shared state.
# - After completing its task, a node updates only the relevant fields.
# - Other nodes can then use those updated values.

    
   


    # 1. User's hiring requirements
    role: str
    location: str
    seniority: str
    work_mode: str
    currency: str
    target_postings: int

    # 2. Clarification and human-in-the-loop
    is_request_clear: bool
    clarification_questions: list[str]
    clarification_fields: list[str]
    clarification_answers: dict[str, Any]


    # 3. Job search planning
    search_plan: dict[str, Any]
    search_approved: bool
    search_attempt: int

    # 4. Retrieved job postings
    job_postings: list[dict[str, Any]]
    search_history: list[dict[str, Any]]
    unique_job_postings: list[dict[str, Any]]

    # 5. Market analysis
    analysis_results: dict[str, Any]

    # 6. Final report
    market_brief: dict[str, Any]
    markdown_report: str

    # 7. Execution tracking and error handling
    run_notes: list[str]
    errors: list[str]
