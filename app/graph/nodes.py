from app.tools.adzuna_tool import search_adzuna_jobs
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


    role_lower = state.get("role", "").lower()

    if "data scientist" in role_lower:
        expansion_queries = ["Machine Learning", "AI Engineer"]
    elif "machine learning" in role_lower:
        expansion_queries = ["AI Engineer", "Data Scientist"]
    else:
        expansion_queries = [
            f"{state.get('role', '')} Specialist",
            f"{state.get('role', '')} Engineer",
        ]
    # Prepare the search configuration
    search_plan = {
        "role": state.get("role", ""),
        "location": state.get("location", ""),
        "seniority": state.get("seniority", ""),
        "work_mode": work_mode,
        "currency": currency,
        "target_postings": target_postings,
        "date_posted_days": 30,
        "current_query": state.get("role", ""),
        "expansion_queries": expansion_queries,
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


def fetch_jobs_node(state: TalentMarketState) -> TalentMarketState:
   
#- Takes the approved job-search configuration.
#- Reads the job role, location and other search parameters.
#- Sends requests to Adzuna using those parameters.
#- Retrieves real job postings.
#- Passes the fetched job data to the next stage of the workflow.
    search_plan = state.get("search_plan", {})

    role = search_plan.get("current_query") or search_plan.get("role", "")
    location = search_plan.get("location", "")

    target_postings = search_plan.get("target_postings", 50)

    # Adzuna supports a maximum of 50 results per page.
    results_per_page = max(1, min(int(target_postings), 50))

    # Invoke the Adzuna LangChain tool
    result = search_adzuna_jobs.invoke({
        "query": role,
        "location": location,
        "page": 1,
        "results_per_page": results_per_page,
    })

    jobs = result.get("jobs", [])
    total_count = result.get("total_count", 0)

    search_history = list(state.get("search_history", []))

    search_history.append({"query": role,"location": location,"jobs": jobs,"total_count": total_count,})

    notes = list(state.get("run_notes", []))

    notes.append(
        f"Fetched {len(jobs)} unique job postings out of "
        f"{total_count} matching Adzuna results."
    )

    return {
        "job_postings": jobs,
        "search_history": search_history,
        "run_notes": notes,
    }




def deduplicate_jobs_node(state: TalentMarketState) -> TalentMarketState:
  #  - Takes job results from different search batches.
  # - Combines all the results into a single list.
  # - Checks for duplicate job postings.
  # - Removes repeated postings.
  # - Keeps only unique job records.

    search_history = state.get("search_history", [])

    unique_jobs = []
    seen_job_ids = set()

    for batch in search_history:
        jobs = batch.get("jobs", [])

        for job in jobs:
            job_id = job.get("job_id")

            if not job_id:
                continue

            if job_id in seen_job_ids:
                continue

            seen_job_ids.add(job_id)
            unique_jobs.append(job)

    notes = list(state.get("run_notes", []))

    total_jobs = sum(len(batch.get("jobs", []))
        for batch in search_history)

    notes.append(
        f"Deduplication completed: {total_jobs} total postings, "
        f"{len(unique_jobs)} unique postings."
    )

    return {
        "unique_job_postings": unique_jobs,
        "run_notes": notes,
    }


def route_after_deduplication(state: TalentMarketState) -> str:
    
    # Decide whether to expand the search or finish.
    

    unique_count = len(state.get("unique_job_postings", []))
    target = state.get("search_plan", {}).get("target_postings", 50)
    search_attempt = state.get("search_attempt", 0)

    if unique_count >= target:
        return "complete"

    if search_attempt < 2:
        expansion_queries = state.get("search_plan", {}).get(
            "expansion_queries", []
        )

        if search_attempt < len(expansion_queries):
            return "expand"

    return "complete"


def expand_search_node(state: TalentMarketState) -> TalentMarketState:
  #  - Checks whether the current search has returned enough jobs.
  # - Identifies when more job postings are needed.
  # - Selects a broader search keyword or job title.
  # - Uses the broader query for the next search attempt.

    search_plan = state.get("search_plan", {})
    search_attempt = state.get("search_attempt", 0)

    expansion_queries = search_plan.get("expansion_queries", [])

    # Select the next query using the current attempt number.
    if search_attempt >= 2 or search_attempt >= len(expansion_queries):
        return {}

    next_query = expansion_queries[search_attempt]

    updated_plan = dict(search_plan)
    updated_plan["current_query"] = next_query

    notes = list(state.get("run_notes", []))
    notes.append(f"Expanding job search using query: {next_query}")

    return {
        "search_plan": updated_plan,
        "search_attempt": search_attempt + 1,
        "run_notes": notes,
    }
