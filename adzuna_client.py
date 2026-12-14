
import os
from urllib import response
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# API credentials
ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY")

# API configuration
BASE_URL = "https://api.adzuna.com/v1/api/jobs"
COUNTRY = "in"
RESULTS_PER_PAGE = 10



def make_api_request(url, params):
    # - Sends an HTTP request to the API.
    # - Waits for the API response.
    # - Checks whether the request was successful.
    # - Handles errors such as connection failures, timeouts, and unsuccessful HTTP responses.
    # - Returns the response if everything works correctly.

    try:
        response = requests.get(url,params=params,timeout=20,)

        response.raise_for_status()

        return response

    except requests.exceptions.Timeout:
        print("Error: Adzuna API request timed out.")

    except requests.exceptions.HTTPError as error:
        status_code = error.response.status_code

        if status_code in (401, 403):
            print("Error: API authentication failed.")

        elif status_code == 429:
            print("Error: API rate limit exceeded.")

        elif status_code >= 500:
            print("Error: Adzuna server is temporarily unavailable.")

        else:
            print(f"API request failed with status {status_code}.")

    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to Adzuna API.")

    except requests.exceptions.RequestException as error:
        print("Unexpected API error:", error)

    return None

def test_connection():
    if not ADZUNA_APP_ID or not ADZUNA_APP_KEY:
        print("Missing Adzuna credentials.")
        return

    url = "https://api.adzuna.com/v1/api/version"

    params = {
        "app_id": ADZUNA_APP_ID,
        "app_key": ADZUNA_APP_KEY,
    }

    response = make_api_request(url, params)

    if response is None:
        return

    print("\nHTTP Status:", response.status_code)
    print("Adzuna API connection successful!")
    print("Response:", response.text[:300])


def handle_job_search_response(response):

# - Checks whether the API response contains valid data.
# - Verifies that job results are available.
# - Extracts the job listings from the response.
# - Returns the extracted job data for further processing.
    # Check HTTP status
    response.raise_for_status()

    # Convert response into JSON
    try:
        data = response.json()
    except ValueError:
        raise ValueError("Adzuna returned an invalid JSON response.")

    # Validate response structure
    if not isinstance(data, dict):
        raise ValueError("Unexpected API response format.")

    jobs = data.get("results", [])
    total_count = data.get("count", 0)

    if not isinstance(jobs, list):
        raise ValueError("Invalid job results format.")

    return {
        "total_count": total_count,
        "jobs": jobs,
    }


def normalize_job(job):
    #- Extracts the job title.
    #- Extracts company name and location.
    #- Retrieves salary information.
    #- Extracts job description and required details.
    #- Collects the job application URL.
    #- Organizes everything into a consistent structure.
    return {
        "job_id": job.get("id"),
        "title": job.get("title", "").strip(),

        "company": job.get("company", {}).get("display_name", "Unknown"),

        "location": job.get("location", {}).get("display_name", "Unknown"),

        "description": job.get("description", "").strip(),

        "posted_date": job.get("created"),

        "job_url": job.get("redirect_url"),

        "salary_min": job.get("salary_min"),
        "salary_max": job.get("salary_max"),

        "salary_is_predicted": job.get("salary_is_predicted"),

        "salary_currency": "INR",
        "salary_period": None,

        "contract_type": job.get("contract_type"),

        "contract_time": job.get("contract_time"),
    }


def validate_and_deduplicate_jobs(jobs):
    
#- Checks whether job records contain valid information.
#- Skips records with missing or invalid required fields.
#- Identifies duplicate job postings.
#- Keeps only unique and valid job records.
    unique_jobs = []
    seen_job_ids = set()

    for job in jobs:

        job_id = job.get("job_id")
        title = job.get("title")

        # Skip records without essential information
        if not job_id or not title:
            continue

        # Skip duplicate job IDs
        if job_id in seen_job_ids:
            continue

        seen_job_ids.add(job_id)
        unique_jobs.append(job)

    return unique_jobs



def search_jobs(query,location,page=1,results_per_page=10):

   # - Takes the job role and location dynamically from the user.
   # - Sends a search request to the Adzuna API.
   # - Retrieves matching job postings.
   # - Normalizes the job data into a standard format.
   # - Removes duplicate and invalid job postings.
   # - Returns a clean list of jobs.

    
    url = f"{BASE_URL}/{COUNTRY}/search/{page}"

    params = {
        "app_id": ADZUNA_APP_ID,
        "app_key": ADZUNA_APP_KEY,
        "what": query,
        "where": location,
        "results_per_page": results_per_page,
        "content-type": "application/json",
    }

    response = make_api_request(url, params)

    if response is None:
        return {
            "total_count": 0,
            "jobs": [],
        }

    result = handle_job_search_response(response)

    normalized_jobs = [
        normalize_job(job)
        for job in result["jobs"]
    ]

    unique_jobs = validate_and_deduplicate_jobs(normalized_jobs)

    return {
        "total_count": result["total_count"],
        "jobs": unique_jobs,
    }

def test_job_search():
    url = f"{BASE_URL}/{COUNTRY}/search/1"

    params = {
        "app_id": ADZUNA_APP_ID,
        "app_key": ADZUNA_APP_KEY,
        "what": "Data Scientist",
        "where": "Bengaluru",
        "results_per_page": 5,
        "content-type": "application/json",
    }

    try:
        response = make_api_request(url, params)

        if response is None:
            return

        print("\nJob Search HTTP Status:", response.status_code)

        result = handle_job_search_response(response)
        jobs = result["jobs"]
        total_count = result["total_count"]

        print("Total matching jobs:", total_count)
        print("Jobs returned:", len(jobs))

        if jobs:
            normalized_jobs = [normalize_job(job) for job in jobs]

            
            unique_jobs = validate_and_deduplicate_jobs(normalized_jobs)
            print("\nNormalized Jobs:", len(normalized_jobs))
            
            print("\nUnique Valid Jobs:", len(unique_jobs))
            for index, job in enumerate(unique_jobs, start=1):
                print(f"\nJob {index}:")
                print("Title:", job["title"])
                print("Company:", job["company"])
                print("Salary:", job["salary_min"], "-", job["salary_max"])
                print("Location:", job["location"])
                print("Posted Date:", job["posted_date"])
        else:
            print("No jobs returned for this search.")

    except requests.exceptions.RequestException as error:
        print("Job search request failed:", error)
        if error.response is not None:
            print("Response:", error.response.text[:300])




if __name__ == "__main__":
    print("App ID loaded:", bool(ADZUNA_APP_ID))
    print("App Key loaded:", bool(ADZUNA_APP_KEY))

    test_connection()
    test_job_search()
