# json_config.py

#ToDo: --sort_by und --sort_dir noch hinzufügen

import json

from config import (
    DEFAULT_COUNTRY, DEFAULT_MAX_DAYS_OLD, MAX_JOB_AGE_DAYS,
    SEARCH_DEFAULTS, SUPPORTED_COUNTRIES,
)
from errors import JobHubError


def config_error(code, **values):
    return JobHubError(source="json_config", code=code, **values)


def normalize_text_list(value, error_code):
    # Einzelne Titel und Ortsnamen genauso behandeln wie Listen mit einem Eintrag.
    # Mehrteilige Namen wie "Platform Engineer" bleiben dabei zusammen.
    # falls wert vorhanden mach daraus ne Liste, falls Liste vorhanden, passt das
    if isinstance(value, str):
        value = [value]
    #falls keine Liste oder kein Wert: Fehler werfen
    if not isinstance(value, list) or not value:
        raise config_error(error_code)

    cleaned = []

    for item in value:
        if not isinstance(item, str):
            raise config_error(error_code)

        item = item.strip()

        if not item:
            raise config_error(error_code)

        cleaned.append(item)

    return cleaned


def validate_search_config(config):
    # Auch eine Liste oder null wäre gültiges JSON.
    # Für ein Suchprofil brauchen wir aber ein Objekt: {...}.
    if not isinstance(config, dict):
        raise config_error("json_config_not_object")

    # Unbekannte Felder melden. Sonst würde z. B. ein Tippfehler wie
    # "locaton" unbemerkt dazu führen, dass der Ortsfilter fehlt.
    allowed_fields = set(SEARCH_DEFAULTS) | {"jobs"}
    unknown_fields = sorted(config.keys() - allowed_fields)

    if unknown_fields:
        raise config_error(
            "json_config_unknown_fields",
            fields=", ".join(unknown_fields),
        )

    # Erst die Standards kopieren, dann die Werte aus der Datei
    # darüberlegen. Auch false, 0 und null werden dabei übernommen.
    settings = SEARCH_DEFAULTS.copy()
    settings.update(config)

    # jobs ist Pflicht. Fehlend und null sind hier beide ungültig.
    jobs = settings.get("jobs")
    if jobs is None:
        raise config_error("json_config_missing_jobs")
    settings["jobs"] = normalize_text_list(jobs, "json_config_invalid_jobs")

    # Ein fehlender Ort oder null bedeutet weiterhin: ohne Ortsfilter suchen.
    if settings["location"] is not None:
        settings["location"] = normalize_text_list(
            settings["location"], "json_config_invalid_location"
        )

    exclude = settings["exclude"]
    if exclude is not None:
        if not isinstance(exclude, str) or not exclude.strip():
            raise config_error("json_config_invalid_text", field="exclude")
        settings["exclude"] = exclude.strip()

    # Beim Land bedeutet auch ein ausdrücklich gesetztes null:
    # Verwende das Standardland.
    if settings["country"] is None:
        settings["country"] = DEFAULT_COUNTRY

    country = settings["country"]
    if not isinstance(country, str) or country not in SUPPORTED_COUNTRIES:
        raise config_error(
            "json_config_invalid_country",
            country=country,
            allowed=", ".join(SUPPORTED_COUNTRIES),
        )

    sort_by = settings["sort_by"]
    if not isinstance(sort_by, str) or sort_by not in ("date", "relevance"):
        raise config_error(
            "json_config_invalid_choice",
            field="sort_by",
            value=sort_by,
            allowed="date, relevance",
        )

    sort_dir = settings["sort_dir"]
    if not isinstance(sort_dir, str) or sort_dir not in ("up", "down"):
        raise config_error(
            "json_config_invalid_choice",
            field="sort_dir",
            value=sort_dir,
            allowed="up, down",
        )

    # JSON-null wird beim Einlesen zu Python-None und bedeutet hier: kein Filter.
    # Alle anderen Werte müssen ganze Zahlen ab 0 sein.
    # type(value) is int schließt True und False aus.
    # isinstance(value, int) würde beide akzeptieren, weil bool von int erbt.
    for field in ("distance", "salary_min"):
        value = settings[field]

        if value is not None and (type(value) is not int or value < 0):
            raise config_error("json_config_invalid_integer", field=field)

    # null darf den Altersfilter nicht ausschalten. Es heißt hier: Standardwert.
    age = settings["max_days_old"]
    if age is None:
        age = DEFAULT_MAX_DAYS_OLD
    if type(age) is not int or not 1 <= age <= MAX_JOB_AGE_DAYS:
        raise config_error("json_config_invalid_age", max_days=MAX_JOB_AGE_DAYS)
    settings["max_days_old"] = age

    # Nur echtes JSON-true oder -false ist erlaubt. "false" ist ein String.
    if not isinstance(settings["full_time_only"], bool):
        raise config_error("json_config_invalid_boolean", field="full_time_only")

    # Auch 0 zählt als angegebene Entfernung und braucht deshalb einen Ort.
    if settings["distance"] is not None and settings["location"] is None:
        raise config_error("json_config_missing_location")

    return settings


def load_search_profiles(path):
    # argparse liefert für --load_config_file bereits ein Path-Objekt.
    try:
        # 'with' sorgt hierbei dafür, dass die Datei automatisch geschlossen wird direkt nach dem Einlesen
        # Ohne "with" wäre folgendes nötig:
        # file = path.open("r", encoding="utf-8")
        # config = json.load(file)
        # file.close()
        with path.open("r", encoding="utf-8") as file:
            config = json.load(file)
    except (OSError, UnicodeDecodeError) as error:
        raise config_error(
            "json_config_read_failed", filename=str(path)
        ) from error
    except json.JSONDecodeError as error:
        raise config_error(
            "json_config_non_valid_json",
            filename=str(path),
            line=error.lineno,
            column=error.colno,
        ) from error

    # Auch eine Datei mit nur einem Profil ergibt intern eine Liste.
    if isinstance(config, dict):
        return [validate_search_config(config)]
    if not isinstance(config, list) or not config:
        raise config_error("json_config_invalid_profiles")

    # Alle Profile prüfen, bevor die erste Suche startet.
    profiles = []
    errors = []

    for index, profile in enumerate(config, start=1):
        try:
            profiles.append(validate_search_config(profile))
        except JobHubError as error:
            error.values["profile"] = index
            errors.append(error)  # Danach läuft die Schleife weiter.

    if errors:
        raise config_error("json_config_profile_errors", errors=errors)

    return profiles  # Nur wenn alle Profile gültig sind.
