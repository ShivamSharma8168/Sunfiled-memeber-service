
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_healthz():
    response = client.get("/healthz")
    assert response.status_code == 200


def test_admin_status():
    response = client.get(
        "/admin/status",
        headers={"X-Tenant-ID": "1"},
    )

    assert response.status_code == 200
    assert "records" in response.json()
    assert "ingestion_jobs" in response.json()


def test_unknown_member_returns_404():
    response = client.get(
        "/v1/members/UNKNOWN-MEMBER-ID",
        headers={"X-Tenant-ID": "1"},
    )

    assert response.status_code == 404


def test_unknown_job_returns_404():
    response = client.get(
        "/v1/ingest/unknown-job-id",
        headers={"X-Tenant-ID": "1"},
    )

    assert response.status_code == 404
