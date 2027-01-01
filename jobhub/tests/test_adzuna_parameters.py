import pytest

from jobhub.adzuna_api_call import parse_job
from jobhub.errors import JobHubError


@pytest.mark.parametrize(
    ("field", "value", "expected_code"),
    [
        pytest.param("id", None, "valid_job_id_necessary", id="id-fehlt"),
        pytest.param("id", "", "valid_job_id_necessary", id="id-leer"),
        pytest.param("id", 1001, "adzuna_field_not_string", id="id-falscher-typ"),
        pytest.param("title", None, "adzuna_required_field_missing", id="titel-fehlt"),
        pytest.param("title", "  ", "adzuna_required_field_is_empty", id="titel-leer"),
        pytest.param("title", 42, "adzuna_field_not_string", id="titel-falscher-typ"),
        pytest.param("redirect_url", None, "adzuna_required_field_missing", id="url-fehlt"),
        pytest.param("redirect_url", "", "adzuna_required_field_is_empty", id="url-leer"),
        pytest.param("redirect_url", 42, "adzuna_field_not_string", id="url-falscher-typ"),
        pytest.param(
            "salary_is_predicted", True,
            "adzuna_field_salary_is_predicted_not_boolean",
            id="gehaltsprognose-true",
        ),
    ],
)
def test_invalid_job_fields(adzuna_job, field, value, expected_code):
    job = adzuna_job.copy()

    if value is None:
        # In der Testtabelle bedeutet None, dass wir den Schlüssel entfernen.
        job.pop(field, None)
    else:
        job[field] = value

    with pytest.raises(JobHubError) as error:
        parse_job(job)

    assert error.value.code == expected_code


def test_missing_salary(adzuna_job):
    job = adzuna_job.copy()
    job.pop("salary_min", None)
    job.pop("salary_max", None)

    parsed = parse_job(job)

    assert parsed["salary_min"] is None
    assert parsed["salary_max"] is None