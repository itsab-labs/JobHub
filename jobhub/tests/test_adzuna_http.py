"""Fehlerfälle von fetch_page ohne echte Adzuna-Anfragen testen."""

from io import BytesIO

import pytest
import requests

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
