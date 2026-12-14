from langgraph.types import Command
from app.graph.workflow import build_graph


def test_clear_request_reaches_search_planning():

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
    assert result["search_attempt"] == 0

    print("Clear request workflow test passed!")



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