from app.tools.adzuna_tool import search_adzuna_jobs
from app.graph.state import TalentMarketState
from langgraph.types import interrupt
from collections import Counter
from datetime import datetime, timedelta, timezone
from statistics import median, quantiles
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
import os
from app.services.skill_extractor import extract_skills
from app.schemas.market_report import MarketReport
from app.schemas.role_validation import RoleValidation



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


def validate_role_specificity(role: str) -> RoleValidation:
    load_dotenv()

    api_key = os.getenv("GOOGLE_API_KEY")

    if not api_key:
        raise ValueError("GOOGLE_API_KEY is missing.")

    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash",google_api_key=api_key,temperature=0.1,)

    structured_llm = llm.with_structured_output(RoleValidation)

    prompt = f"""
    You are an expert recruitment taxonomy and job-market analyst.

    Determine whether the given job title is specific enough to search for
    relevant job postings and generate a meaningful market report.

    
    Job title: {role}

    Evaluation guidelines:

    1. A title is TOO BROAD if it represents multiple substantially different
    occupations or professional specializations.

    2. A title is SPECIFIC if it identifies a recognizable occupation that
    recruiters commonly use in job postings.

    3. Do not demand further specialization when the title already identifies
    a recognized professional occupation.

    Examples of broad titles:
    - Engineer
    - Developer
    - Analyst
    - Designer
    - Manager
    - Software Engineer

    Examples of sufficiently specific titles:
    - Data Analyst
    - Business Analyst
    - Financial Analyst
    - Backend Developer
    - Frontend Developer
    - React Developer
    - Data Scientist
    - Machine Learning Engineer
    - DevOps Engineer
    - UI/UX Designer

    Important rules:
    - Evaluate the actual meaning of the title, not just its length.
    - Data Analyst is a sufficiently specific occupation.
    - Do not confuse a broad occupational family with a recognized job title.
    - Do not reject a specific occupation because it has multiple industries.
    - Do not ask about seniority, location, salary, or work mode.
    - If the title is broad, ask exactly one concise clarification question.
    - If the title is sufficiently specific, do not ask a question.
    """
    return structured_llm.invoke(prompt)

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
    clarification_fields = []

    for field, question in required_fields.items():
        value = state.get(field)

        if not value or not str(value).strip():
            missing_questions.append(question)
            clarification_fields.append(field)

    if missing_questions:
        return {
            "is_request_clear": False,
            "clarification_questions": missing_questions,
            "clarification_fields": clarification_fields,
        }

    role = state.get("role", "").strip()

    try:
        validation = validate_role_specificity(role)
    except Exception as error:
        raise RuntimeError(
            f"Unable to validate job role specificity using Gemini: {error}"
        ) from error

    if not validation.is_specific:
        missing_questions.append(
            validation.clarification_question
            or "Could you specify the exact job role you want to hire for?"
        )
        clarification_fields.append("role")

    return {
        "is_request_clear": len(missing_questions) == 0,
        "clarification_questions": missing_questions,
        "clarification_fields": clarification_fields,
    }




def search_planning_node(state: TalentMarketState) -> TalentMarketState:
    #- Reads the user's hiring requirements.
    #- Decides what parameters should be used for the job search.
    #- Creates a search configuration for the next step.

    # Apply defaults for optional fields


    load_dotenv()

    role = state.get("role", "").strip()

    work_mode = state.get("work_mode") or "Any"
    currency = state.get("currency") or "INR"
    target_postings = state.get("target_postings") or 50

    expansion_queries = []

    try:
        api_key = os.getenv("GOOGLE_API_KEY")

        if not api_key:
            raise ValueError("GOOGLE_API_KEY is missing.")

        llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash",google_api_key=api_key,temperature=0.1,)

        prompt = f"""
        You are an expert recruitment market researcher.

        The original hiring role is: {role}

        Suggest exactly two alternative job titles that are
        closely related to this role and would help discover
        additional relevant job postings.

        Rules:
        - Consider the role's actual responsibilities and domain.
        - Do not suggest unrelated occupations.
        - Do not simply append generic words like Specialist
          or Engineer.
        - Do not repeat the original role.
        - Return only a valid JSON array containing two strings.
        - Do not include explanations or markdown.

        Example format:
        ["Alternative Title 1", "Alternative Title 2"]
        """

        response = llm.invoke(prompt)

        generated_queries = json.loads(response.content)

        if not isinstance(generated_queries, list):
            raise ValueError("Gemini did not return a JSON array.")

        expansion_queries = [
            query.strip()
            for query in generated_queries
            if isinstance(query, str)
            and query.strip()
            and query.strip().lower() != role.lower()
        ]

        # Remove duplicate suggestions.
        expansion_queries = list(dict.fromkeys(expansion_queries))

        if len(expansion_queries) != 2:
            raise ValueError("Gemini did not return two valid alternatives.")

    except Exception as error:
        print(f"Gemini search planning failed: {error}")
        expansion_queries = []

    search_plan = {
        "role": role,
        "location": state.get("location", ""),
        "seniority": state.get("seniority", ""),
        "work_mode": work_mode,
        "currency": currency,
        "target_postings": target_postings,
        "date_posted_days": 30,
        "current_query": role,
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

    questions = state.get("clarification_questions", [])
    fields = state.get("clarification_fields", [])

    answers = interrupt({
        "message": "Please clarify the hiring information.",
        "questions": questions,
        "fields": fields,
    })

    if not isinstance(answers, dict):
        raise ValueError("Clarification answers must be provided as a dictionary.")

    updated_state = {}

    for field, question in zip(fields, questions):
        answer = answers.get(field, answers.get(question))

        if answer is None or not str(answer).strip():
            raise ValueError(
                f"A valid answer is required for: {question}"
            )

        updated_state[field] = str(answer).strip()

    updated_state["clarification_answers"] = answers

    return updated_state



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



def market_analysis_node(state: TalentMarketState) -> TalentMarketState:
    
    #Analyze job demand and employer activity from unique postings.
    

    jobs = state.get("unique_job_postings", [])

        # Extract valid salary ranges
    salary_ranges = []

    for job in jobs:
        minimum = job.get("salary_min")
        maximum = job.get("salary_max")

        if minimum is None or maximum is None:
            continue

        try:
            minimum = float(minimum)
            maximum = float(maximum)

            if minimum <= 0 or maximum < minimum:
                continue

            


            raw_predicted = job.get("salary_is_predicted", False)

            if isinstance(raw_predicted, str):
                is_predicted = raw_predicted.strip().lower() in {
                    "true", "1", "yes"
                }
            else:
                is_predicted = bool(raw_predicted)

            salary_ranges.append({
                "min": minimum,
                "max": maximum,
                "midpoint": (minimum + maximum) / 2,
                "is_predicted": is_predicted,
            })
        except (ValueError, TypeError):
            continue

    # Calculate salary statistics
    salary_midpoints = [
        item["midpoint"] for item in salary_ranges
    ]

    if salary_midpoints:
        salary_statistics = {
            "currency": "INR",
            "period": "unspecified",
            "minimum_salary": min(item["min"] for item in salary_ranges),
            "maximum_salary": max(item["max"] for item in salary_ranges),
            "median_salary": median(salary_midpoints),
            "middle_50_percent": {
                "p25": quantiles(salary_midpoints, n=4)[0]
                    if len(salary_midpoints) >= 2 else salary_midpoints[0],
                "p75": quantiles(salary_midpoints, n=4)[2]
                    if len(salary_midpoints) >= 2 else salary_midpoints[0],
            },
            "salary_disclosed_count": sum(
                not item["is_predicted"] for item in salary_ranges
            ),
            "salary_predicted_count": sum(
                item["is_predicted"] for item in salary_ranges
            ),
            "salary_missing_count": len(jobs) - len(salary_ranges),
            "salary_disclosure_percentage": round(
                sum(not item["is_predicted"] for item in salary_ranges)
                / len(jobs) * 100, 2
            ) if jobs else 0,
        }
    else:
        salary_statistics = {
            "currency": "INR",
            "period": "unspecified",
            "minimum_salary": None,
            "maximum_salary": None,
            "median_salary": None,
            "middle_50_percent": {"p25": None, "p75": None},
            "salary_disclosed_count": 0,
            "salary_predicted_count": 0,
            "salary_missing_count": len(jobs),
            "salary_disclosure_percentage": 0,
        }
    # Count postings by employer.
    employer_counts = Counter(
        job.get("company", "").strip()
        for job in jobs
        if job.get("company", "").strip()
    )

    # Calculate basic demand metrics.
    total_postings = len(jobs)
# Extract skills from each job posting.
    skill_counts = Counter()

    for job in jobs:
        description = job.get("description", "")

        skills = extract_skills(description)

        # Count each skill only once per posting.
        unique_skills = {
            skill.strip().lower()
            for skill in skills
            if isinstance(skill, str) and skill.strip()
        }

        skill_counts.update(unique_skills)

    # Rank skills by posting frequency.
    top_skills = [
        {
            "skill": skill,
            "posting_count": count,
            "demand_percentage": round(
                count / total_postings * 100, 2
            ) if total_postings else 0,
        }
        for skill, count in skill_counts.most_common(20)
    ]
    total_employers = len(employer_counts)

    top_employers = [
        {
            "company": company,
            "posting_count": count,
        }
        for company, count in employer_counts.most_common(10)
    ]

        # Analyze how recently jobs were posted
    now = datetime.now(timezone.utc)
    jobs_last_7_days = 0
    jobs_last_30_days = 0
    unparsed_dates = 0

    for job in jobs:
        posted_date = job.get("posted_date")

        if not posted_date:
            unparsed_dates += 1
            continue

        try:
            posted = datetime.fromisoformat(
                posted_date.replace("Z", "+00:00")
            )

            if posted.tzinfo is None:
                posted = posted.replace(tzinfo=timezone.utc)

            age = now - posted

            if timedelta(0) <= age <= timedelta(days=7):
                jobs_last_7_days += 1

            if timedelta(0) <= age <= timedelta(days=30):
                jobs_last_30_days += 1

        except (ValueError, TypeError):
            unparsed_dates += 1

    analysis = {
        "job_demand": {
            "total_postings": total_postings,
            "total_employers": total_employers,
            "average_postings_per_employer": (
                round(total_postings / total_employers, 2)
                if total_employers else 0
            ),
        },
        "employer_activity": {
            "top_employers": top_employers,
        },
        "skill_demand": {
            "top_skills": top_skills,
            "total_unique_skills": len(skill_counts),
        },
        "recency": {
            "jobs_last_7_days": jobs_last_7_days,
            "jobs_last_30_days": jobs_last_30_days,
            "unparsed_dates": unparsed_dates,
        },
        "salary_analysis": salary_statistics,
    }

    notes = list(state.get("run_notes", []))
    notes.append(
        f"Market demand analysis completed using {total_postings} unique postings."
    )

    return {
        "analysis_results": analysis,
        "run_notes": notes,
    }


def report_generation_node(state: TalentMarketState) -> TalentMarketState:
    
    #Generate a validated job market report using Gemini.
    

    load_dotenv()

    api_key = os.getenv("GOOGLE_API_KEY")

    if not api_key:
        raise ValueError("GOOGLE_API_KEY is missing.")

    analysis = state.get("analysis_results", {})
    search_plan = state.get("search_plan", {})

    total_postings = analysis.get("job_demand", {}).get("total_postings", 0)

    if total_postings == 0:
        notes = list(state.get("run_notes", []))
        notes.append(
            "Report generation skipped: no job postings were "
            "available for reliable market analysis."
        )

        return {
            "market_brief": {},
            "run_notes": notes,
        }

    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash",google_api_key=api_key,temperature=0.1,)

    structured_llm = llm.with_structured_output(MarketReport)

    prompt = f"""
    You are an expert recruitment market analyst.

    Generate a concise job market report using the data below.

    Hiring requirements:
    - Role: {search_plan.get("role", "")}
    - Location: {search_plan.get("location", "")}
    - Seniority: {search_plan.get("seniority", "")}

    Market analysis:
    {json.dumps(analysis, indent=2)}

    Instructions:
    1. Write a summary in 2-3 sentences.
    2. Provide meaningful market insights.
    3. Every insight must include confidence and posting_count.
    4. Recommend relevant job titles and top skills.
    5. Provide salary guidance using the available salary data.
    6. Never invent salary figures.
    7. Salary period is unspecified. Do not assume annual or monthly.
    8. If salary data is unavailable, clearly say so.
    9. Hiring outlook must be exactly one of:
       Favourable, Competitive, Hard to fill.
    10. Explain the reason for the hiring outlook.
    11. Include execution notes where relevant.
    """

    report = structured_llm.invoke(prompt)

    notes = list(state.get("run_notes", []))
    notes.append("Validated market report generated successfully.")

    # Convert the validated report into Markdown
    markdown_report = f"""
    # TalentScope AI - Job Market Report

    ## Summary
    {report.summary}

    ## Market Insights
    {chr(10).join(
        f"- **{item.insight}** (Confidence: {item.confidence}, "
        f"Postings: {item.posting_count})"
        for item in report.insights
    )}

    ## Recommendations

    ### Recommended Job Titles
    {chr(10).join(f"- {title}" for title in report.recommendations.recommended_job_titles)}

    ### Salary Guidance
    {report.recommendations.salary_guidance}

    ### Top Skills
    {chr(10).join(f"- {skill}" for skill in report.recommendations.top_skills)}

    ## Hiring Outlook
    **{report.hiring_outlook.status}**

    {report.hiring_outlook.reason}

    ## Run Notes
    {chr(10).join(f"- {note}" for note in report.run_notes + notes)}
    """

    return {
        "market_brief": report.model_dump(),
        "markdown_report": markdown_report,
        "run_notes": notes,
    }
