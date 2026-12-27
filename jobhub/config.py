import tomllib
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = PACKAGE_DIR.parent

CONFIG_PATH = PROJECT_DIR / "config.toml"
LOCALES_DIR = PACKAGE_DIR / "locales"

def _load_toml() -> dict:
    try:
        with CONFIG_PATH.open("rb") as file:
            return tomllib.load(file)
    except (OSError, ValueError) as error:
        raise ValueError(f"Fehler beim Laden von {CONFIG_PATH} ({error})") from error


def _required(section: str, key: str, expected_type: type):
    table = _CONFIG.get(section)
    if not isinstance(table, dict):
        raise ValueError(f"In config.toml fehlt die Tabelle [{section}].")

    value = table.get(key)
    if type(value) is not expected_type:
        raise ValueError(f"[{section}].{key} braucht den Typ {expected_type.__name__}.")
    if isinstance(value, str) and not value.strip():
        raise ValueError(f"[{section}].{key} darf nicht leer sein.")
    return value


_CONFIG = _load_toml()

# Anwendung
LANGUAGE = _required("app", "language", str)
DEFAULT_LANGUAGE = "en"
SUPPORTED_LANGUAGES = {"de", "en"}

# Suche
DEFAULT_COUNTRY = _required("search", "country", str)
DEFAULT_MAX_DAYS_OLD = _required("search", "max_days_old", int)
MAX_JOB_AGE_DAYS = 30

SUPPORTED_COUNTRIES = [
    "at", "de", "fr", "es", "it", "gb", "us", "au", "be", "br",
    "ca", "ch", "in", "mx", "nl", "nz", "pl", "sg", "za",
]

SEARCH_DEFAULTS = {
    "country": DEFAULT_COUNTRY,
    "location": None,
    "distance": None,
    "salary_min": None,
    "full_time_only": False,
    "max_days_old": DEFAULT_MAX_DAYS_OLD,
    "exclude": None,
}

# Adzuna
RESULTS_PER_PAGE = _required("adzuna", "results_per_page", int)
MAX_PAGES_PER_SEARCH = _required("adzuna", "max_pages_per_search", int)
QUICK_RESULTS_PER_PAGE = 5

# Datenbank und Dateipfade
TESTING = _required("database", "testing", bool)
DB_PATH = Path(_required("database", "path", str))
DB_PATH_TEST = Path(_required("database", "test_path", str))
ACTIVE_DB_PATH = DB_PATH_TEST if TESTING else DB_PATH

REJECTED_JOBS_DIR = Path(_required("output", "rejected_jobs_dir", str))
DEFAULT_PROFILE_PATH = PROJECT_DIR / _required("import", "default_profile_file", str)

if LANGUAGE not in SUPPORTED_LANGUAGES:
    raise ValueError(f"Nicht unterstützte Sprache in config.toml ({LANGUAGE}).")

if DEFAULT_COUNTRY not in SUPPORTED_COUNTRIES:
    raise ValueError(f"Nicht unterstütztes Suchland in config.toml ({DEFAULT_COUNTRY}).")

if not 1 <= DEFAULT_MAX_DAYS_OLD <= MAX_JOB_AGE_DAYS:
    raise ValueError(f"max_days_old muss zwischen 1 und {MAX_JOB_AGE_DAYS} liegen.")

if RESULTS_PER_PAGE < 1 or MAX_PAGES_PER_SEARCH < 1:
    raise ValueError("Die Adzuna-Seitengröße und das Seitenlimit müssen positiv sein.")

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