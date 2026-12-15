
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from app.graph.state import TalentMarketState
from app.graph.nodes import (intake_node,clarification_node,human_clarification_node,search_planning_node,fetch_jobs_node,
                             deduplicate_jobs_node,expand_search_node,route_after_deduplication,market_analysis_node,
                             report_generation_node,)

def route_after_clarification(state: TalentMarketState) -> str:
    #    Decide whether the hiring request needs clarification.


    if state.get("is_request_clear", False):
        return "clear"

    return "needs_clarification"


def build_graph(checkpointer=None):
    # - Connects all the workflow nodes.
    # - Defines how information moves between nodes.
    # - Sets up the conditions for moving between different steps.
    # - Compiles the workflow so it can be executed.

    # Create the graph using our shared state
    builder = StateGraph(TalentMarketState)

    # Register workflow nodes
    builder.add_node("intake", intake_node)
    builder.add_node("clarification", clarification_node)
    builder.add_node("human_clarification", human_clarification_node)
    builder.add_node("search_planning", search_planning_node)
    builder.add_node("fetch_jobs", fetch_jobs_node)
    builder.add_node("deduplicate_jobs", deduplicate_jobs_node)
    builder.add_node("expand_search", expand_search_node)
    builder.add_node("market_analysis", market_analysis_node)
    builder.add_node("report_generation", report_generation_node)

    # Define the execution order
    builder.add_edge(START, "intake")
    builder.add_edge("intake", "clarification")

    # Route based on whether required information is available
    builder.add_conditional_edges(
        "clarification",
        route_after_clarification,
        {
            "clear": "search_planning",
            "needs_clarification": "human_clarification",
        },
    )

    # Recheck the request after receiving human answers
    builder.add_edge("human_clarification", "clarification")

    builder.add_edge("search_planning", "fetch_jobs")

    builder.add_edge("fetch_jobs", "deduplicate_jobs")

    builder.add_conditional_edges("deduplicate_jobs",
        route_after_deduplication,
        {
            "expand": "expand_search",
            "complete": "market_analysis",
        },
    )

    builder.add_edge("expand_search", "fetch_jobs")
    builder.add_edge("market_analysis", "report_generation")
    builder.add_edge("report_generation", END)

    # Use an in-memory checkpointer by default
    if checkpointer is None:
        checkpointer = InMemorySaver()

    return builder.compile(checkpointer=checkpointer)





