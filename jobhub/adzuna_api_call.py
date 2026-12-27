"""
Datei: adzuna_api_call.py

Status: Version 0.1 alpha :-)

Ruft Adzuna seitenweise ab und prüft jede Anzeige einzeln.
"""

# packages from the python universe :-) ----------
import math
import os
from datetime import UTC, datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

# own modules ------------------------------------------
from .config import MAX_PAGES_PER_SEARCH, QUICK_RESULTS_PER_PAGE, RESULTS_PER_PAGE
from .errors import JobHubError

# .env neben dieser Python-Datei laden.
load_dotenv(Path(__file__).resolve().parent / ".env")


def utc_now():
    # ISO-Text lässt sich direkt als JSON schreiben; +00:00 bedeutet UTC.
    return datetime.now(UTC).isoformat()


def search_jobs_adzuna(args, *, quick=False):
    """Liefert jede verarbeitete Seite einzeln an den Aufrufer."""
    app_id = os.getenv("ADZUNA_APP_ID")
    app_key = os.getenv("ADZUNA_APP_KEY")

    if not app_id or not app_key:
        raise JobHubError(source="adzuna", code="missing_credentials")

    page_size = QUICK_RESULTS_PER_PAGE if quick else RESULTS_PER_PAGE
    page_limit = 1 if quick else MAX_PAGES_PER_SEARCH

    params = {
        "app_id": app_id,
        "app_key": app_key,
        "what": args.jobs,
        "results_per_page": page_size,
        "max_days_old": args.max_days_old,
    }

    if args.location:
        params["where"] = args.location
        if args.distance is not None:
            params["distance"] = args.distance
    if args.salary_min is not None:
        params["salary_min"] = args.salary_min
    if args.full_time_only:
        params["full_time"] = "1"
    if args.exclude is not None:
        params["what_exclude"] = args.exclude

    raw_count = 0
    count = None
    total_pages = None
    pages_to_fetch = None

    for page in range(1, page_limit + 1):
        url = f"https://api.adzuna.com/v1/api/jobs/{args.country}/search/{page}"
        requested_at = utc_now()
        try:
            data, fetched_at = fetch_page(url, params)
        except JobHubError as error:
            # Auch ein fehlgeschlagener Aufruf hat einen Zeitpunkt und eine Seite.
            error.values.update(requested_at=requested_at, page=page)
            raise

        results = data["results"]
        raw_count += len(results)

        # Calculate the planned number of pages from the first API response.
        if page == 1:
            count = data.get("count")

            if type(count) is int and count >= len(results):
                total_pages = math.ceil(count / page_size)
                pages_to_fetch = min(total_pages, page_limit)
            else:
                count = None

        # Im Kurzmodus auch dann nur fünf Rohdatensätze prüfen, falls
        # der Anbieter mehr als angefragt zurückliefert.
        jobs, rejected_jobs = parse_page(results[:page_size] if quick else results)
        more_pages = has_more_pages(data, raw_count, page_size)

        # yield gibt die Seite sofort weiter. Erst beim nächsten Durchlauf
        # ruft diese Funktion die nächste Seite ab.
        yield {
            "page": page,
            "count": count,
            "total_pages": total_pages,
            "pages_to_fetch": pages_to_fetch,
            "requested_at": requested_at,
            "fetched_at": fetched_at,
            "jobs": jobs,
            "rejected_jobs": rejected_jobs,
            "page_limit_reached": not quick and page == page_limit and more_pages
        }

        if not more_pages:
            break

        if pages_to_fetch is not None and page >= pages_to_fetch:
            break


def fetch_page(url, params):
    """Fragt eine Seite ab und prüft, ob die Antwort als Ganzes lesbar ist."""
    try:
        response = requests.get(
            url,
            params=params,
            headers={"Accept": "application/json"},
            timeout=10,
        )
        fetched_at = utc_now()
        response.raise_for_status()

    except requests.exceptions.Timeout as error:
        raise JobHubError(source="adzuna", code="timeout") from error
    except requests.exceptions.HTTPError as error:
        code = (
            error.response.status_code
            if error.response is not None
            else "request_failed_or_non_valid"
        )
        raise JobHubError(source="adzuna", code=code) from error
    except requests.exceptions.RequestException as error:
        raise JobHubError(
            source="adzuna", code="request_failed_or_non_valid"
        ) from error

    try:
        data = response.json()
    except requests.exceptions.JSONDecodeError as error:
        raise JobHubError(source="adzuna", code="adzuna_non_valid_json") from error

    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise JobHubError(source="adzuna", code="api_repsonse_not_valid_list_of_jobs")

    return data, fetched_at


def has_more_pages(data, raw_count, page_size):
    # count zählt alle Treffer dieser Suche. Auch ungültige und doppelte
    # Anzeigen belegen auf der API-Seite einen Platz und zählen hier mit.
    page_count = len(data["results"])
    if page_count == 0:
        return False
    total = data.get("count")
    if type(total) is int and total >= page_count:
        return raw_count < total
    # Ohne brauchbares count ist eine kurze Seite unser Abbruchsignal.
    return page_count >= page_size


def parse_page(results):
    jobs = []
    rejected_jobs = []

    for position, result in enumerate(results, start=1):
        try:
            job = parse_job(result)
        except JobHubError as error:
            # Nur diese Anzeige überspringen. HTTP-Fehler entstehen in fetch_page.
            rejected_jobs.append(
                {
                    "position_on_page": position,
                    "raw_job": result,
                    "error": {
                        "source": error.source,
                        "code": error.code,
                        "message_key": error.message_key,
                        "details": error.values,
                    },
                }
            )
            continue
        jobs.append(job)

    return jobs, rejected_jobs


def parse_job(result):
    """Prüft einen Adzuna-Rohdatensatz und baut daraus einen JobHub-Job."""
    if not isinstance(result, dict):
        raise JobHubError(source="adzuna", code="dict_format_necessary")
    if not result.get("id"):
        raise JobHubError(source="adzuna", code="valid_job_id_necessary")

    company = get_object(result, "company")
    location = get_object(result, "location")

    return {
        "source": "adzuna",
        "external_id": get_text(result, "id", required=True),
        "title": get_text(result, "title", required=True),
        "url": get_text(result, "redirect_url", required=True),
        "company": get_text(company, "display_name"),
        "location": get_text(location, "display_name"),
        "contract_time": get_text(result, "contract_time"),
        "created_by_provider": get_text(result, "created"),
        "description_excerpt": get_text(result, "description"),
        "salary_min": get_number(result, "salary_min"),
        "salary_max": get_number(result, "salary_max"),
        "salary_is_predicted": get_prediction_flag(result),
    }


# -----------------------------------------
def get_text(data, key, *, required=False):
    value = data.get(key)

    if value is None:
        if required:
            raise JobHubError(
                source="adzuna", code="adzuna_required_field_missing", field=key
            )
        return None

    if not isinstance(value, str):
        raise JobHubError(source="adzuna", code="adzuna_field_not_string", field=key)

    value = value.strip()

    if not value:
        if required:
            raise JobHubError(
                source="adzuna", code="adzuna_required_field_is_empty", field=key
            )
        return None

    return value


# -----------------------------------------
def get_object(data, key):
    value = data.get(key)

    if value is None:
        return {}

    if not isinstance(value, dict):
        raise JobHubError(
            source="adzuna", code="adzuna_field_not_dictionary", field=key
        )

    return value


# -----------------------------------------
def get_prediction_flag(data):
    value = data.get("salary_is_predicted")

    if value is None:
        return None

    if isinstance(value, (str, int)) and not isinstance(value, bool):
        if value in ("0", 0):
            return False
        if value in ("1", 1):
            return True

    raise JobHubError(
        source="adzuna", code="adzuna_field_salary_is_predicted_not_boolean"
    )


# -----------------------------------------
def get_number(data, key):
    value = data.get(key)

    if value is None:
        return None

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise JobHubError(source="adzuna", code="adzuna_field_not_number", field=key)

    return value
