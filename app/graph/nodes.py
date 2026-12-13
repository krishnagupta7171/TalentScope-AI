
from typing import Any

from streamlit import user

from app.graph.state import TalentMarketState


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
