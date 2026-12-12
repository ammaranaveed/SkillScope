"""Tests for the FastAPI backend (tiny models, a small database, no internet)."""

from dataclasses import replace

from fastapi.testclient import TestClient

from backend.main import create_app
from skillscope.ml.labels import family_of


def _client(settings) -> TestClient:
    return TestClient(create_app(settings))


# ---- health ------------------------------------------------------------------------------
def test_health_ok(client):
    data = client.get("/api/health").json()
    assert data["status"] == "ok"
    assert data["database"] == "ok"
    assert data["jobs"] == 4
    assert data["models"] == {"title_skills": True, "skills_only": True}


def test_health_is_degraded_without_models(api_settings, tmp_path):
    settings = replace(api_settings, models_dir=tmp_path / "none")
    data = _client(settings).get("/api/health").json()
    assert data["status"] == "degraded"
    assert data["models"] == {"title_skills": False, "skills_only": False}


# ---- predict -----------------------------------------------------------------------------
def test_predict_with_title_and_skills(client):
    response = client.post(
        "/api/predict", json={"job_title": "Senior Data Engineer", "skills": "spark, aws, airflow"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["skills_only"]["predictions"][0]["label"] == "Data Engineer"
    # In this tiny toy dataset the metadata is tied to each class, so only the role family is checked.
    assert family_of(data["title_skills"]["predictions"][0]["label"]) == "Data Engineer"
    assert data["family_agreement"] is True
    assert data["skills_used"] == ["spark", "aws", "airflow"]
    assert data["notes"]
    scores = [item["score"] for item in data["skills_only"]["predictions"]]
    assert scores == sorted(scores, reverse=True)


def test_predict_skills_only_when_no_title(client):
    data = client.post("/api/predict", json={"skills": ["spark", "aws", "kafka"]}).json()
    assert data["title_skills"] is None
    assert "job title" in data["unavailable"]["title_skills"]
    assert data["skills_only"]["predictions"][0]["label"] == "Data Engineer"
    assert data["family_agreement"] is None


def test_predict_title_only(client):
    data = client.post("/api/predict", json={"job_title": "Data Engineer"}).json()
    assert data["skills_only"] is None
    assert "skill" in data["unavailable"]["skills_only"]
    assert data["title_skills"] is not None
    assert data["skills_used"] == []


def test_predict_needs_some_input(client):
    response = client.post("/api/predict", json={})
    assert response.status_code == 422
    assert "job title" in response.json()["detail"]


def test_predict_validates_input(client):
    assert client.post("/api/predict", json={"job_title": "x" * 201}).status_code == 422
    assert client.post("/api/predict", json={"skills": ["a"] * 51}).status_code == 422


def test_predict_gives_503_when_models_are_missing(api_settings, tmp_path):
    settings = replace(api_settings, models_dir=tmp_path / "no-models")
    response = _client(settings).post(
        "/api/predict", json={"job_title": "Data Analyst", "skills": "sql"}
    )
    assert response.status_code == 503


def test_skills_only_ignores_the_title(client):
    first = client.post("/api/predict", json={"job_title": "Data Scientist", "skills": "spark, aws"})
    second = client.post("/api/predict", json={"job_title": "Cloud Engineer", "skills": "spark, aws"})
    assert first.json()["skills_only"]["predictions"] == second.json()["skills_only"]["predictions"]


# ---- jobs --------------------------------------------------------------------------------
def test_jobs_list_is_newest_first_with_families(client):
    data = client.get("/api/jobs").json()
    assert data["total"] == 4
    assert [item["title"] for item in data["items"]] == [
        "Data Analyst", "Senior Data Engineer", "Backend Software Engineer", "Sales Executive",
    ]
    assert [item["role_family"] for item in data["items"]] == [
        "Data Analyst", "Data Engineer", "Software Engineer", None,
    ]
    first = data["items"][0]
    assert first["source_name"] == "Remotive"
    assert first["url"].startswith("https://example.com/")
    assert "description" not in first
    assert {entry["name"] for entry in data["attribution"]} == {"Arbeitnow", "Remotive"}


def test_jobs_filters(client):
    assert client.get("/api/jobs", params={"source": "remotive"}).json()["total"] == 1
    assert client.get("/api/jobs", params={"remote": "true"}).json()["total"] == 1
    assert client.get("/api/jobs", params={"remote": "false"}).json()["total"] == 3
    assert client.get("/api/jobs", params={"skill": "python"}).json()["total"] == 2
    assert client.get("/api/jobs", params={"q": "engineer"}).json()["total"] == 2
    by_family = client.get("/api/jobs", params={"family": "Data Analyst"}).json()
    assert by_family["total"] == 1
    assert by_family["items"][0]["role_family"] == "Data Analyst"


def test_jobs_pagination(client):
    data = client.get("/api/jobs", params={"limit": 2, "offset": 2}).json()
    assert data["total"] == 4
    assert [item["title"] for item in data["items"]] == ["Backend Software Engineer", "Sales Executive"]


def test_jobs_unknown_family_is_rejected(client):
    assert client.get("/api/jobs", params={"family": "Wizard"}).status_code == 422


def test_jobs_search_text_is_escaped(client):
    response = client.get("/api/jobs", params={"q": "100%"})
    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_job_filter_options(client):
    data = client.get("/api/jobs/filters").json()
    assert {item["source"]: item["jobs"] for item in data["sources"]} == {"arbeitnow": 3, "remotive": 1}
    assert len(data["families"]) == 7
    assert "python" in data["top_skills"]


# ---- analytics ---------------------------------------------------------------------------
def test_overview(client):
    data = client.get("/api/analytics/overview").json()
    live = data["live"]
    assert live["total_jobs"] == 4
    assert {item["source"]: item["jobs"] for item in live["by_source"]} == {"arbeitnow": 3, "remotive": 1}
    assert live["jobs_with_skills"] == 3
    assert live["remote_share"] == 0.25
    assert {item["label"]: item["count"] for item in live["role_families"]} == {
        "Data Engineer": 1, "Data Analyst": 1, "Software Engineer": 1,
    }
    assert live["outside_families"] == 1
    assert data["historical"]["totals"]["rows"] == 100


def test_overview_without_the_historical_report(api_settings, tmp_path):
    settings = replace(api_settings, reports_dir=tmp_path / "none")
    data = _client(settings).get("/api/analytics/overview").json()
    assert data["historical"] is None
    assert data["live"]["total_jobs"] == 4


def test_skills_overview(client):
    data = client.get("/api/analytics/skills").json()
    assert data["historical"]["top_skills"][0]["skill"] == "sql"
    assert data["historical"]["top_pairs"][0]["pair"] == ["python", "sql"]
    assert data["live"]["top_skills"][0]["skill"] == "python"
    assert data["live"]["top_skills"][0]["count"] == 2


def test_skills_overview_needs_the_historical_report(api_settings, tmp_path):
    settings = replace(api_settings, reports_dir=tmp_path / "none")
    response = _client(settings).get("/api/analytics/skills")
    assert response.status_code == 404
    assert "build_historical_summary" in response.json()["detail"]


def test_trends(client):
    data = client.get("/api/analytics/trends").json()
    assert len(data["monthly_postings"]) == 1
    assert "sql" in data["monthly_skill_share"]


# ---- models, sync, drift -----------------------------------------------------------------
def test_models(client):
    data = client.get("/api/models").json()
    by_track = {item["track"]: item for item in data["models"]}
    assert set(by_track) == {"skills_only", "title_skills"}
    assert all(item["available"] for item in by_track.values())
    assert by_track["skills_only"]["test_metrics"]["macro_f1"] == 0.4


def test_sync_status(client):
    data = client.get("/api/sync/status").json()
    sources = {item["source"]: item for item in data["sources"]}
    assert sources["arbeitnow"]["last_successful_sync"] == "2026-12-06T10:05:00+00:00"
    assert isinstance(sources["arbeitnow"]["hours_since_last_success"], float)
    assert sources["remotive"]["last_successful_sync"] is None
    assert sources["remotive"]["last_run_status"] == "failed"
    assert len(data["recent_runs"]) == 2
    assert data["total_jobs"] == 4


def test_drift(client):
    data = client.get("/api/drift").json()
    assert data["drift"]["rules_version"] == "v3"
    assert data["weak_label_validation"]["reliable"] == ["Data Analyst"]
    assert data["notes"]
    assert isinstance(data["generated_at"], str)


def test_drift_needs_its_report(api_settings, tmp_path):
    settings = replace(api_settings, reports_dir=tmp_path / "none")
    response = _client(settings).get("/api/drift")
    assert response.status_code == 404
    assert "evaluate_drift" in response.json()["detail"]


# ---- cross-cutting -----------------------------------------------------------------------
def test_cors_allows_only_the_frontend_origin(client):
    allowed = client.options(
        "/api/predict",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    blocked = client.options(
        "/api/predict",
        headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in blocked.headers


def test_openapi_lists_the_endpoints(client):
    paths = client.get("/openapi.json").json()["paths"]
    for path in ("/api/health", "/api/predict", "/api/jobs", "/api/models", "/api/sync/status", "/api/drift"):
        assert path in paths


def test_family_of_helper():
    assert family_of("Senior Data Engineer") == "Data Engineer"
    assert family_of("Cloud Engineer") == "Cloud Engineer"


def test_root_redirects_to_the_docs(client):
    response = client.get("/", follow_redirects=False)
    assert response.status_code in (302, 307)
    assert response.headers["location"].endswith("/docs")    