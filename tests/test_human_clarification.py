
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from app.graph.state import TalentMarketState
from app.graph.nodes import human_clarification_node


def test_human_clarification_pause_and_resume():

    # Create a small graph for testing the clarification node
    builder = StateGraph(TalentMarketState)

    builder.add_node("human_clarification", human_clarification_node)

    builder.add_edge(START, "human_clarification")
    builder.add_edge("human_clarification", END)

    # Add a checkpointer
    checkpointer = InMemorySaver()

    graph = builder.compile(checkpointer=checkpointer)

    # Simulate a request with missing location
    initial_state = {
        "role": "Data Scientist",
        "location": "",
        "clarification_fields": ["location"],
        "seniority": "Mid-level",

        "clarification_questions": [
            "Which city or location should I search in?"
        ],
        
    }

    config = {
        "configurable": {
            "thread_id": "test-thread-1"
        }
    }

    # First invocation should pause
    paused_result = graph.invoke(initial_state, config)

    assert paused_result["__interrupt__"]

    # Resume with the user's answer
    final_result = graph.invoke(
        Command(resume={"location": "Bengaluru"}),
        config
    )

    assert final_result["location"] == "Bengaluru"

    print("Human clarification pause and resume successful!")
