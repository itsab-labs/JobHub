def test_adzuna_job_can_be_modified(adzuna_job):
    assert adzuna_job["title"] == "Junior DevOps Engineer"
    adzuna_job["title"] = "Geänderter Titel"


def test_adzuna_page_has_invalid_job_in_the_middle(adzuna_page_with_invalid_job):
    first, invalid, last = adzuna_page_with_invalid_job["results"]

    assert first["id"] == "1001"
    assert first["title"] == "Junior DevOps Engineer"
    assert "id" not in invalid
    assert last["id"] == "1003"