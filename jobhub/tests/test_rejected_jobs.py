import json

import jobhub.adzuna_api_call as adzuna
import jobhub.main as jobhub_main
from jobhub.database import connect_db


def test_import_saves_job_without_id_to_rejected_json(
    adzuna_page_with_invalid_job, monkeypatch, tmp_path
):
    # Der Suchcode prüft, ob Zugangsdaten gesetzt sind.
    monkeypatch.setenv("ADZUNA_APP_ID", "test-id")
    monkeypatch.setenv("ADZUNA_APP_KEY", "test-key")

    # Beim Seitenabruf bekommt JobHub deine Fixture als API-Antwort.
    def fake_fetch_page(url, params):
        return adzuna_page_with_invalid_job, "2027-01-01T10:00:00+00:00"

    monkeypatch.setattr(adzuna, "fetch_page", fake_fetch_page)

    # JSON und SQLite-Datenbank landen in Pytests temporärem Verzeichnis.
    monkeypatch.setattr(jobhub_main, "REJECTED_JOBS_DIR", tmp_path)

    def connect_test_db():
        return connect_db(tmp_path / "jobhub_test.db")

    monkeypatch.setattr(jobhub_main, "connect_db", connect_test_db)

    run = jobhub_main.main(["--jobs", "Data Engineer", "--quick"])

    rejected_path = run["rejected_jobs_path"]
    assert rejected_path is not None
    assert rejected_path.is_file()

    rejected_jobs = json.loads(rejected_path.read_text(encoding="utf-8"))
    assert len(rejected_jobs) == 1

    rejected = rejected_jobs[0]
    assert rejected["position_on_page"] == 2
    assert rejected["raw_job"] == adzuna_page_with_invalid_job["results"][1]
    assert rejected["error"]["code"] == "valid_job_id_necessary"

    assert [job["external_id"] for job in run["jobs"]] == ["1001", "1003"]