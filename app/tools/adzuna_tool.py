from langchain_core.tools import tool

from adzuna_client import search_jobs


@tool
def search_adzuna_jobs(query: str,location: str,page: int = 1,results_per_page: int = 10,) -> dict:
    """
    Search real job postings using the Adzuna API.

    Args:
        query: Job title or keywords to search.
        location: City or location for the job search.
        page: Search results page number.
        results_per_page: Number of postings to retrieve.
    """
#- Accepts a job title or keywords from the user.
#- Accepts the location where the user wants to search.
#- Uses the specified page number to retrieve results.
#- Controls how many job postings are fetched per request.
#- Sends the search request to Adzuna.
#- Extracts and normalizes the job details.
#- Removes duplicate and invalid postings.
#- Returns the total matching job count and cleaned job listings.
    return search_jobs(query=query,
        location=location, page=page,results_per_page=results_per_page,)
