
from typing import Any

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
