import pytest


@pytest.fixture
def adzuna_job():
    return {
        "id": "1001",
        "title": "Junior DevOps Engineer",
        "redirect_url": "https://example.com/jobs/1001",
    }


@pytest.fixture
def adzuna_page_with_invalid_job(adzuna_job):
    return {
        "count": 3,
        "results": [
            adzuna_job,
            {
                "title": "Anzeige ohne ID",
                "redirect_url": "https://example.com/jobs/1002",
            },
            {
                "id": "1003",
                "title": "Data Engineer",
                "redirect_url": "https://example.com/jobs/1003",
            },
        ],
    }