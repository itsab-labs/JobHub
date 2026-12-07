# packages from the python universe :-) ----------
import argparse
from pathlib import Path

from config import DEFAULT_MAX_DAYS_OLD, MAX_JOB_AGE_DAYS

def parse_options(argv=None):

    parser = argparse.ArgumentParser(description="Suche nach Stellenanzeigen.",
                                     epilog="Beispiel: python main.py --help",
                                     prog="JobHub (c) Basti xD")

    input_group_01 = parser.add_mutually_exclusive_group(required=True)

    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s v0.1"
    )

    input_group_01.add_argument(
        "--jobs", "-j",
        type=str,
        metavar="JOB",
        help="jobdescription, e.g. --job 'DevOps'",
    )
    input_group_01.add_argument(
        "--load_config_file", "--lcf",
        type=Path,
        metavar="config.json",
        help=(
            "Load one or more search profiles from a JSON file."
            "Lists can also be created for ‘jobs’ and ‘location’ in each profile."
        ),
    )
    input_group_01.add_argument(
        "--create_job_template", "--cjt",
        help="Create a job template (json) to be read-in.",
        nargs="?",
        const="compact_full",
        choices=("compact_full",),
    )

    parser.add_argument(
        "--filename",
        type=Path,
        help="filename for the chosen template"
    )

    parser.add_argument(
        "--exclude", "--excl",
        type=str,
        metavar="EXCLUDE",
        help="Exclude certain words from the job description, e.g. --exclude 'Python'\n"
             " if there are more than on word, separate them by a blanc," 
             "e.g. --exclude 'Python Java'",
    )

    parser.add_argument(
        "--location", "-l",
        type=str,
        metavar="LOCATION",
        help="Location to search for jobs, e.g. --location 'Wien'",
    )

    parser.add_argument(
        "--distance", "-d",
        type=int,
        metavar="DISTANCE in km",
        help="Distance in kilometers to search for jobs, e.g. --distance 50",
    )

    parser.add_argument(
        "--country", "-c",
        type=str,
        choices=("at", "de", "fr", "es", "it", "gb", "us", "au", "be", "br", "ca", "ch", "in", "mx", "nl", "nz", "pl", "sg", "za"),
        default="at",
        help="Country to search for jobs, e.g. --country at",
    )

    parser.add_argument(
        "--salary_min", "-s",
        type=int,
        help="The minimum salary we wish to get results for, e.g. --salary_min 50000",
    )

    parser.add_argument(
        "--full_time_only", "--fto",
        action="store_true",
        help=f"Only show full time jobs, e.g. --full_time_only, default: %(default)s",
    )

    parser.add_argument(
        "--max_days_old", "--mdo",
        type=int,
        metavar="DAYS",
        default=DEFAULT_MAX_DAYS_OLD,
        help=f"max days old of job offers in days (1 to {MAX_JOB_AGE_DAYS}, Default: %(default)s).",
    )

    parser.add_argument(
        "--sort_by",
        choices=["date", "relevance"],
        default="date",
        help="Sort the results by date or relevance (default: %(default)s).",
    )

    parser.add_argument(
        "--sort_dir",
        choices=["up", "down"],
        default="up",
        help="Sort the results in ascending or descending order (default: %(default)s).",
    )

    parser.add_argument(
        "--quick",
        action="store_true",
        help="Retrieves only page 1 with up to five results per search combination.",
    )

    options = parser.parse_args(argv)

    if not 1 <= options.max_days_old <= MAX_JOB_AGE_DAYS:
        parser.error(f"--max_days_old must be between 1 and {MAX_JOB_AGE_DAYS}.")

    if options.distance is not None:
        if options.location is None:
            parser.error("--distance may only be specified together with --location.")
        if options.distance < 0:
            parser.error("--distance must not be negative.")

    if options.filename is None and options.create_job_template is not None:
        parser.error("--create_job_template requires --filename.")

    return options
