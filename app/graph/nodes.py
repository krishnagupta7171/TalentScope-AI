
from typing import Any

from streamlit import user

from app.graph.state import TalentMarketState
from langgraph.types import interrupt

def intake_node(state: TalentMarketState) -> TalentMarketState:
    # - Reads hiring details from the shared state.
    # - Cleans and organizes the provided information.
    # - Returns standardized values so other nodes can use them easily.

    return {
        "role": (state.get("role") or "").strip(),
        "location": (state.get("location") or "").strip(),
        "seniority": (state.get("seniority") or "").strip(),
        "work_mode": (state.get("work_mode") or "").strip(),
        "currency": (state.get("currency") or "").strip().upper(),
    }




def clarification_node(state: TalentMarketState) -> TalentMarketState:
    #- Checks if all required hiring details are available.
    #- Identifies missing information.
    #- Generates questions to ask the user for the missing details.

    required_fields = {
        "role": "What job role are you hiring for?",
        "location": "Which city or location should I search in?",
        "seniority": "What experience level are you targeting?",
    }

    missing_questions = []

    for field, question in required_fields.items():
        value = state.get(field)

        if not value or not str(value).strip():
            missing_questions.append(question)

    return {
        "is_request_clear": len(missing_questions) == 0,
        "clarification_questions": missing_questions,
    }



def search_planning_node(state: TalentMarketState) -> TalentMarketState:
    #- Reads the user's hiring requirements.
    #- Decides what parameters should be used for the job search.
    #- Creates a search configuration for the next step.

    # Apply defaults for optional fields
    work_mode = state.get("work_mode") or "Any"
    currency = state.get("currency") or "INR"
    target_postings = state.get("target_postings") or 50

    # Prepare the search configuration
    search_plan = {
        "role": state.get("role", ""),
        "location": state.get("location", ""),
        "seniority": state.get("seniority", ""),
        "work_mode": work_mode,
        "currency": currency,
        "target_postings": target_postings,
        "date_posted_days": 30,
    }

    return {
        "search_plan": search_plan,
        "search_attempt": 0,
    }



def human_clarification_node(state: TalentMarketState) -> TalentMarketState:
    # - Stops the workflow temporarily.
    # - Asks the user to provide the missing details.
    # - Waits for the user's response before continuing.

    required_fields = ["role", "location", "seniority"]

    missing_fields = [
        field
        for field in required_fields
        if not state.get(field) or not str(state.get(field)).strip()
    ]

    # Pause execution and request answers from the user
    answers = interrupt({
        "message": "Please provide the missing hiring information.",
        "questions": state.get("clarification_questions", []),
        "missing_fields": missing_fields,
    })

    # Update the shared state with the user's answers
    return {
        field: str(answers.get(field, state.get(field, ""))).strip()
        for field in missing_fields
    } | {
        "clarification_answers": answers
    }
