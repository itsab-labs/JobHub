"""
Datei: main.py

Coordinates the search: profiles, pages, results, and error log.

Version 0.2
"""

# packaages from the python universe :)
import json
import sys
from argparse import Namespace
from datetime import UTC, datetime
from pathlib import Path
from contextlib import closing

from database import connect_db, initialize_db, save_jobs
from adzuna_api_call import utc_now
import my_parser

# s own modules
from adzuna_api_call import search_jobs_adzuna
from config import (
    MAX_PAGES_PER_SEARCH,
    QUICK_RESULTS_PER_PAGE,
    REJECTED_JOBS_DIR,
    SEARCH_DEFAULTS,
    TEMPLATE_COMPACT_FULL,
    DEFAULT_PROFILE_PATH,
)
from errors import JobHubError
from json_config import load_search_profiles
from translations import translate



def main(argv=None):
    args = my_parser.parse_options(argv)

    if args.create_job_template is not None:
        filename = args.filename #or Path("template_generated.json")
        write_template(args.create_job_template, filename)
        return

    profile_path = (
        DEFAULT_PROFILE_PATH if args.use_default_profile else args.load_config_file
    )

    try:
        if profile_path is None:
            searches = [args]
        else:
            profiles = load_search_profiles(profile_path)
            searches = build_search_requests(profiles)
    except JobHubError as error:
        raise SystemExit(format_error(error)) from None

    print(translate("searches_planned", count=len(searches)), flush=True)
    if args.quick:
        print(
            translate("quick_search_enabled", size=QUICK_RESULTS_PER_PAGE), flush=True
        )

    run = run_searches(searches, quick=args.quick)

    # Auch wenn eine spätere Seite fehlgeschlagen ist, vorhandene Jobs ausgeben
    # und die bis dahin abgelehnten Anzeigen speichern.
    if run["jobs"] or run["request_error"] is None:
        print_search_results(run["jobs"])
    print(
        translate(
            "search_run_summary",
            jobs=len(run["jobs"]),
            rejected=len(run["rejected_jobs"]),
        )
    )
    if run["last_request_at"] is not None:
        print(translate("search_last_request_at", time=run["last_request_at"]))
    for search_number in run["limited_searches"]:
        print(
            translate(
                "search_page_limit_reached",
                search=search_number,
                limit=MAX_PAGES_PER_SEARCH,
            ),
            file=sys.stderr,
        )

    failures = []
    if run["request_error"] is not None:
        failures.append(format_error(run["request_error"]))
    try:
        path = save_rejected_jobs(run["rejected_jobs"], REJECTED_JOBS_DIR)
    except JobHubError as error:
        failures.append(format_error(error))
    else:
        run["rejected_jobs_path"] = path
        if path is not None:
            print(translate("rejected_jobs_saved", path=path))

    if run["jobs"]:
        seen_at = utc_now()
        with closing(connect_db()) as connection:
            initialize_db(connection)
            save_jobs(connection, run["jobs"], seen_at)



    if failures:
        raise SystemExit("\n".join(failures))

    return run


def format_error(error):
    # Ein Sammelfehler enthält Einzelfehler.
    # Jeden davon formatieren und die fertigen Texte zeilenweise verbinden.
    if error.code == "json_config_profile_errors":
        return "\n".join(
            format_error(single_error) for single_error in error.values["errors"]
        )

    # Hier landen die Einzelfehler. Ihre Meldung wird übersetzt.
    text = translate(error.message_key, **error.values)

    if error.values.get("profile") is not None:
        text = translate(
            "json_config_profile_error",
            profile=error.values["profile"],
            message=text,
        )

    if error.values.get("page") is not None:
        text = translate(
            "search_page_error",
            search=error.values["search_number"],
            page=error.values["page"],
            message=text,
        )

    return f"{error.source}: {text} [{error.code}]"


def build_search_requests(profiles):
    searches = []
    for profile_number, profile in enumerate(profiles, start=1):
        locations = profile["location"]
        if locations is None:
            locations = [None]

        for title in profile["jobs"]:
            for location in locations:
                # Adzuna bekommt pro Anfrage genau einen Titel und ggf. einen Ort.
                # Die übrigen Filter kommen unverändert aus demselben Profil.
                settings = profile.copy()
                settings["jobs"] = title
                settings["location"] = location
                settings["profile_number"] = profile_number
                searches.append(Namespace(**settings))
    return searches


def run_searches(searches, *, quick=False):
    """Führt Seiten und Suchprofile zusammen. Lässt sich später aus Flask aufrufen."""
    jobs_by_id = {}
    rejected_jobs = []
    last_request_at = None
    request_error = None
    limited_searches = []

    for search_number, args in enumerate(searches, start=1):
        print(
            translate(
                "search_progress",
                current=search_number,
                total=len(searches),
                job=args.jobs,
                location=args.location or translate("location_unspecified"),
            ),
            flush=True,
        )
        # Nur Suchfilter speichern, keine Dateipfade oder Zugangsdaten.
        # grundlage für später für prio4 projekt
        search_context = {
            "number": search_number,
            "profile_number": getattr(args, "profile_number", None),
            "jobs": args.jobs,
        }
        for field in SEARCH_DEFAULTS:
            search_context[field] = getattr(args, field)

        try:
            for batch in search_jobs_adzuna(args, quick=quick):
                # Display search information after receiving the first page.
                if batch["page"] == 1:
                    if batch["count"] is not None:
                        print(
                            translate("search_total_hits", count=batch["count"]),
                            flush=True,
                        )

                        print(
                            translate(
                                "search_pages_planned",
                                available=batch["total_pages"],
                                planned=batch["pages_to_fetch"],
                            ),
                            flush=True,
                        )

                    else:
                        print(translate("search_count_unknown"), flush=True)

                # Display the progress for every retrieved page.
                if batch["pages_to_fetch"]:
                    print(
                        translate(
                            "search_page_progress",
                            current=batch["page"],
                            total=batch["pages_to_fetch"],
                        ),
                        flush=True,
                    )

                else:
                    print(
                        translate("search_page_retrieved", current=batch["page"]),
                        flush=True,
                    )

                last_request_at = batch["requested_at"]
                match = {
                    "search": search_context,
                    "page": batch["page"],
                    "fetched_at": batch["fetched_at"],
                }
                merge_jobs(jobs_by_id, batch["jobs"], match)

                for rejected in batch["rejected_jobs"]:
                    error = rejected["error"]
                    error["message"] = translate(
                        error["message_key"], **error["details"]
                    )
                    rejected_jobs.append({**rejected, "match": match})

                if batch["page_limit_reached"]:
                    limited_searches.append(search_number)

        except JobHubError as error:
            # Ein Seitenfehler ist kein Anzeigenfehler. Wir beenden den Abruf,
            # damit z. B. nach einem API-Limit keine weiteren Requests rausgehen.
            error.values["search_number"] = search_number
            last_request_at = error.values.get("requested_at", last_request_at)
            request_error = error
            break

    return {
        "jobs": list(jobs_by_id.values()),
        "rejected_jobs": rejected_jobs,
        "last_request_at": last_request_at,
        "request_error": request_error,
        "limited_searches": limited_searches,
    }


def merge_jobs(jobs_by_id, jobs, match):
    # Derselbe Anbieter kann in mehreren Ländern abgefragt werden.
    # Ohne garantierte ID-Eindeutigkeit über Ländergrenzen gehört das Land zum Schlüssel.
    country = match["search"]["country"]
    for job in jobs:
        key = (job["source"], country, job["external_id"])
        if key not in jobs_by_id:
            jobs_by_id[key] = {**job, "country": country, "matches": []}

        # Die Anzeige steht nur einmal in der Gesamtliste. Ihre Treffer aus
        # verschiedenen Abfragen oder Seiten bleiben trotzdem erhalten.
        matches = jobs_by_id[key]["matches"]
        if match not in matches:
            matches.append(match)


def save_rejected_jobs(rejected_jobs, directory):
    if not rejected_jobs:
        return None

    # Ein Dateiname pro Lauf. 'x' schützt vorhandene Fehlerdateien vor Überschreiben.
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S_%fZ")
    path = directory / f"rejected_jobs_{stamp}.json"
    try:
        directory.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as file:
            json.dump(rejected_jobs, file, indent=2, ensure_ascii=False)
            file.write("\n")
    except OSError as error:
        raise JobHubError(
            source="output", code="rejected_jobs_write_failed", path=str(path)
        ) from error
    return path


def print_search_results(jobs):
    if not jobs:
        print(f"{translate('no_matching_jobs_found')}")
        return

    for job in jobs:
        print(f"{job['external_id']} | {job['title']} ({job['country']})")
        print(f"{job['company']} | {job['location']}")
        print(job["url"])
        print()


def write_template(template_type: str, filename: Path):
    if template_type == "compact_full":
        with filename.open("x", encoding="utf-8") as file:
            json.dump(TEMPLATE_COMPACT_FULL, file, indent=4, ensure_ascii=False)


# muss IMMER ganz am Ende stehen - sonst erkennt python die ganzen anderen funktionen nicht
if __name__ == "__main__":
    main()
