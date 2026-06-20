from fastapi.testclient import TestClient

from backend.app import app


client = TestClient(app)


def test_invalid_job_id_is_clean_404():
    response = client.get("/api/status/not-a-job")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "JOB_NOT_FOUND"


def test_invalid_plan_options_returns_stable_error():
    response = client.post("/api/plan-video", data={"options": "{}"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_OPTIONS"

