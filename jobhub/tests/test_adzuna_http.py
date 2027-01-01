"""Fehlerfälle von fetch_page ohne echte Adzuna-Anfragen testen."""

import json
from io import BytesIO

import pytest
import requests

import jobhub.main as jobhub_main
from jobhub import adzuna_api_call
from jobhub.errors import JobHubError


URL = "https://example.invalid/jobs/at/search/1"


@pytest.mark.parametrize(
    ("status_code", "message_key"),
    [
        (400, "adzuna_incorrect_parameters"),
        (404, "adzuna_resource_not_found"),
        (410, "adzuna_authorisation_failed"),
        (429, "adzuna_rate_limit"),
        (500, "adzuna_server_error"),
        (503, "adzuna_server_error"),
    ],
)
def test_fetch_page_maps_http_error(monkeypatch, status_code, message_key):
    # requests wertet den Status in raise_for_status() selbst aus.
    response = requests.Response()
    response.url = URL
    response.status_code = status_code

    def fake_get(url, **kwargs):
        return response

    monkeypatch.setattr(adzuna_api_call.requests, "get", fake_get)

    with pytest.raises(JobHubError) as caught:
        adzuna_api_call.fetch_page(URL, {})

    assert caught.value.source == "adzuna"
    assert caught.value.code == str(status_code)
    assert caught.value.message_key == message_key


@pytest.mark.parametrize(
    ("exception_type", "expected_code"),
    [
        (requests.exceptions.Timeout, "timeout"),
        (requests.exceptions.ConnectionError, "request_failed_or_non_valid"),
    ],
)
def test_fetch_page_maps_request_error(monkeypatch, exception_type, expected_code):
    # Der Abruf scheitert, bevor eine HTTP-Antwort vorliegt.
    def fake_get(url, **kwargs):
        raise exception_type("Simulierter Abruffehler")

    monkeypatch.setattr(adzuna_api_call.requests, "get", fake_get)

    with pytest.raises(JobHubError) as caught:
        adzuna_api_call.fetch_page(URL, {})

    assert caught.value.code == expected_code


def test_fetch_page_rejects_invalid_json(monkeypatch):
    # HTTP 200 lässt die Statusprüfung passieren. Der Fehler entsteht beim JSON-Lesen.
    response = requests.Response()
    response.url = URL
    response.status_code = 200
    response.raw = BytesIO(b"kein JSON")
    response.encoding = "utf-8"

    def fake_get(url, **kwargs):
        return response

    monkeypatch.setattr(adzuna_api_call.requests, "get", fake_get)

    with pytest.raises(JobHubError) as caught:
        adzuna_api_call.fetch_page(URL, {})

    assert caught.value.code == "adzuna_non_valid_json"


@pytest.fixture
def adzuna_credentials(monkeypatch):
    # Fiktive Werte, damit der Suchlauf unabhängig von der lokalen .env startet.
    app_id = "fixture-adzuna-id"
    app_key = "fixture-adzuna-key"
    monkeypatch.setenv("ADZUNA_APP_ID", app_id)
    monkeypatch.setenv("ADZUNA_APP_KEY", app_key)
    return app_id, app_key


def json_response(url, payload, status_code=200):
    response = requests.Response()
    response.url = url
    response.status_code = status_code
    response.encoding = "utf-8"
    response.raw = BytesIO(json.dumps(payload).encode("utf-8"))
    return response


def test_search_passes_parameters_and_accepts_empty_page(monkeypatch, adzuna_credentials):
    calls = []

    def fake_get(url, *, params, headers, timeout):
        calls.append((url, params.copy(), headers, timeout))
        return json_response(url, {"count": 0, "results": []})

    monkeypatch.setattr(adzuna_api_call.requests, "get", fake_get)
    args = jobhub_main.my_parser.parse_options([
        "--jobs", "DevOps", "--location", "Wien", "--distance", "20",
        "--country", "at", "--salary_min", "50000", "--fto",
        "--max_days_old", "14", "--exclude", "Java",
    ])

    pages = list(adzuna_api_call.search_jobs_adzuna(args))

    assert len(pages) == 1
    assert pages[0]["jobs"] == []
    assert pages[0]["rejected_jobs"] == []
    app_id, app_key = adzuna_credentials
    assert calls == [(
        "https://api.adzuna.com/v1/api/jobs/at/search/1",
        {
            "app_id": app_id,
            "app_key": app_key,
            "what": "DevOps",
            "results_per_page": adzuna_api_call.RESULTS_PER_PAGE,
            "max_days_old": 14,
            "where": "Wien",
            "distance": 20,
            "salary_min": 50000,
            "full_time": "1",
            "what_exclude": "Java",
        },
        {"Accept": "application/json"},
        10,
    )]


def test_quick_mode_processes_at_most_five_results(
    monkeypatch, adzuna_credentials, adzuna_job
):
    jobs = [dict(adzuna_job, id=str(1001 + index)) for index in range(7)]
    calls = []

    def fake_get(url, *, params, **kwargs):
        calls.append((url, params["results_per_page"]))
        return json_response(url, {"count": 20, "results": jobs})

    monkeypatch.setattr(adzuna_api_call.requests, "get", fake_get)
    args = jobhub_main.my_parser.parse_options(["--jobs", "DevOps", "--country", "at"])

    pages = list(adzuna_api_call.search_jobs_adzuna(args, quick=True))

    # Die simulierte API liefert sieben Anzeigen trotz der angeforderten fünf.
    assert calls == [("https://api.adzuna.com/v1/api/jobs/at/search/1", 5)]
    assert len(pages) == 1
    assert [job["external_id"] for job in pages[0]["jobs"]] == [
        "1001", "1002", "1003", "1004", "1005",
    ]


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"count": 0}, id="results-fehlt"),
        pytest.param({"results": {}}, id="results-ist-dictionary"),
        pytest.param({"results": None}, id="results-ist-null"),
    ],
)
def test_fetch_page_requires_results_list(monkeypatch, payload):
    def fake_get(url, **kwargs):
        return json_response(url, payload)

    monkeypatch.setattr(adzuna_api_call.requests, "get", fake_get)

    with pytest.raises(JobHubError) as caught:
        adzuna_api_call.fetch_page(URL, {})

    assert caught.value.code == "api_repsonse_not_valid_list_of_jobs"


def test_second_page_error_stops_cli_without_exposing_credentials(
    monkeypatch, capsys, tmp_path, adzuna_credentials, adzuna_job
):
    # Drei Seiten wären verfügbar. Der Fehler auf Seite 2 muss den Lauf beenden.
    monkeypatch.setattr(adzuna_api_call, "RESULTS_PER_PAGE", 1)
    monkeypatch.setattr(adzuna_api_call, "MAX_PAGES_PER_SEARCH", 3)
    calls = []

    def fake_get(url, **kwargs):
        calls.append(url)
        if len(calls) == 1:
            return json_response(url, {"count": 3, "results": [adzuna_job]})
        return json_response(url, {}, status_code=429)

    monkeypatch.setattr(adzuna_api_call.requests, "get", fake_get)
    original_connect_db = jobhub_main.connect_db
    monkeypatch.setattr(
        jobhub_main, "connect_db", lambda: original_connect_db(tmp_path / "jobs.db")
    )
    monkeypatch.setattr(jobhub_main, "REJECTED_JOBS_DIR", tmp_path)

    with pytest.raises(SystemExit) as caught:
        jobhub_main.main(["--jobs", "DevOps", "--country", "at"])

    assert calls == [
        "https://api.adzuna.com/v1/api/jobs/at/search/1",
        "https://api.adzuna.com/v1/api/jobs/at/search/2",
    ]
    error_text = str(caught.value)
    expected_message = jobhub_main.translate(
        "search_page_error",
        search=1,
        page=2,
        message=jobhub_main.translate("adzuna_rate_limit"),
    )
    assert error_text == f"adzuna: {expected_message} [429]"

    # pytest fängt SystemExit ab. Seine Meldung würde sonst auf stderr erscheinen.
    captured = capsys.readouterr()
    output = captured.out + captured.err + error_text
    for credential in adzuna_credentials:
        assert credential not in output
