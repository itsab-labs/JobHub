from pathlib import Path

# general stuff
LANGUAGE = "de"
DEFAULT_LANGUAGE = "en"
SUPPORTED_LANGUAGES = {"de", "en"}
LOCALES_DIR = Path(__file__).resolve().parent / "locales"

# default-values to be safe
DEFAULT_COUNTRY = "at"
MAX_JOB_AGE_DAYS = 30  # Obergrenze für das Suchfenster.
DEFAULT_MAX_DAYS_OLD = 14  # Hier kannst du z. B. 7 als Standard setzen.
SEARCH_DEFAULTS = {
    "country": DEFAULT_COUNTRY,
    "location": None,
    "distance": None,
    "salary_min": None,
    "full_time_only": False,
    "max_days_old": DEFAULT_MAX_DAYS_OLD,
    "exclude": None,
    "sort_by": "date",
    "sort_dir": "up",
}


# other stuff
SUPPORTED_COUNTRIES = [
    "at",
    "de",
    "fr",
    "es",
    "it",
    "gb",
    "us",
    "au",
    "be",
    "br",
    "ca",
    "ch",
    "in",
    "mx",
    "nl",
    "nz",
    "pl",
    "sg",
    "za",
]

# adzuna --------------------
RESULTS_PER_PAGE = 50
MAX_PAGES_PER_SEARCH = 10  # Schutz vor zu vielen API-Aufrufen pro Suche.
QUICK_RESULTS_PER_PAGE = 5  # --quick ruft nur Seite 1 mit dieser Größe ab.
REJECTED_JOBS_DIR = Path("rejected_jobs")

TEMPLATE_COMPACT_FULL = {
    "jobs": "DevOps",
    "country": "at",
    "location": "Wien",
    "distance": 20,
    "salary_min": 4000,
    "full_time_only": False,
    "max_days_old": DEFAULT_MAX_DAYS_OLD,
    "exclude": "Java C# Softwareentwicklung",
}

# database -------------
TESTING = True

DB_PATH_TEST = Path("jobhub_test.db")
DB_PATH = Path("jobhub.db")

ACTIVE_DB_PATH = DB_PATH_TEST if TESTING else DB_PATH
