from langgraph.types import Command
from app.graph.workflow import build_graph
from app.graph.nodes import route_after_deduplication, expand_search_node
from types import SimpleNamespace
import app.graph.nodes as nodes

def test_clear_request_reaches_search_planning(monkeypatch):

    monkeypatch.setattr(
        nodes,
        "validate_role_specificity",
        lambda role: SimpleNamespace(
            is_specific=True,
            clarification_question=None,
        ),
    )

    class FakeResponse:
        content = '["Machine Learning Engineer", "AI Engineer"]'

    class FakeGemini:
        def __init__(self, *args, **kwargs):
            pass

        def invoke(self, prompt):
            return FakeResponse()

    monkeypatch.setattr(
        nodes,
        "ChatGoogleGenerativeAI",
        FakeGemini,
    )

    graph = build_graph()

    initial_state = {
        "role": "Data Scientist",
        "location": "Bengaluru",
        "seniority": "Mid-level",
        "work_mode": "Remote",
        "currency": "INR",
        "target_postings": 50,
    }

    config = {
        "configurable": {
            "thread_id": "clear-request-test"
        }
    }

    result = graph.invoke(initial_state, config)

    assert result["is_request_clear"] is True
    assert result["search_plan"]["role"] == "Data Scientist"
    assert result["search_plan"]["location"] == "Bengaluru"
    assert result["search_plan"]["expansion_queries"] == [
        "Machine Learning Engineer",
        "AI Engineer",
    ]  

def test_incomplete_request_pauses_and_resumes():

    graph = build_graph()

    initial_state = {
        "role": "Data Scientist",
        "location": "",
        "seniority": "Mid-level",
        "work_mode": "Remote",
        "currency": "INR",
        "target_postings": 50,
    }

    config = {
        "configurable": {
            "thread_id": "incomplete-request-test"
        }
    }

    # Start the graph; it should pause for clarification
    paused_result = graph.invoke(initial_state, config)

    assert paused_result["__interrupt__"]

    # Simulate the user answering the clarification question
    final_result = graph.invoke(Command(resume={"location": "Bengaluru"}),config,)

    # Verify that the graph resumed and completed
    assert final_result["location"] == "Bengaluru"
    assert final_result["is_request_clear"] is True
    assert final_result["search_plan"]["location"] == "Bengaluru"

    print("Human-in-the-loop workflow test passed!")



def test_workflow_fetches_jobs():

    graph = build_graph()

    initial_state = {
        "role": "Data Scientist",
        "location": "Bengaluru",
        "seniority": "Mid-level",
        "target_postings": 5,
    }

    config = {
        "configurable": {
            "thread_id": "test-fetch-jobs"
        }
    }

    result = graph.invoke(initial_state, config)

    assert len(result["job_postings"]) > 0
    assert result["search_plan"]["role"] == "Data Scientist"
    assert result["run_notes"]

    print("Workflow job-fetching test passed!")




def test_search_expands_when_below_target():
    state = {
        "unique_job_postings": [{}] * 10,
        "search_plan": {
            "target_postings": 50,
            "expansion_queries": ["Machine Learning", "AI Engineer"],
        },
        "search_attempt": 0,
    }

    assert route_after_deduplication(state) == "expand"


def test_search_stops_when_target_reached():
    state = {
        "unique_job_postings": [{}] * 50,
        "search_plan": {"target_postings": 50},
        "search_attempt": 0,
    }

    assert route_after_deduplication(state) == "complete"


def test_search_stops_after_two_expansions():
    state = {
        "unique_job_postings": [{}] * 10,
        "search_plan": {
            "target_postings": 50,
            "expansion_queries": ["Machine Learning", "AI Engineer"],
        },
        "search_attempt": 2,
    }

    assert route_after_deduplication(state) == "complete"


def test_expansion_selects_next_query():
    state = {
        "search_attempt": 0,
        "search_plan": {
            "role": "Data Scientist",
            "current_query": "Data Scientist",
            "expansion_queries": ["Machine Learning", "AI Engineer"],
        },
        "run_notes": [],
    }

    result = expand_search_node(state)

    assert result["search_plan"]["current_query"] == "Machine Learning"
    assert result["search_attempt"] == 1
