from fastapi.testclient import TestClient

from app.auth import create_access_token
from app.main import app


def _user(uid: int, role: str, team_id: int | None = 1, can_assign_review: bool = False) -> dict:
    return {
        "id": uid,
        "email": f"u{uid}@practice.local",
        "full_name": f"User {uid}",
        "role": role,
        "rank_order": 5,
        "team_id": team_id,
        "team_name": "Databricks",
        "manager_id": None,
        "can_assign_review": can_assign_review,
        "is_active": True,
    }


def test_consultant_cannot_create_or_review_tasks(monkeypatch):
    consultant = _user(10, "consultant")
    monkeypatch.setattr("app.auth.fetch_user_by_id", lambda db, uid: consultant)
    token = create_access_token(consultant)

    client = TestClient(app)
    resp = client.post(
        "/api/tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Test", "task_type": "training", "deadline": "2026-12-31", "assignee_ids": [10]},
    )
    assert resp.status_code == 403

    resp_rev = client.get("/api/tasks/pending-review", headers={"Authorization": f"Bearer {token}"})
    assert resp_rev.status_code == 403


def test_return_requires_comment(monkeypatch):
    lead = _user(3, "lead")
    monkeypatch.setattr("app.auth.fetch_user_by_id", lambda db, uid: lead)
    token = create_access_token(lead)

    client = TestClient(app)
    resp = client.post(
        "/api/tasks/assignments/1/review",
        headers={"Authorization": f"Bearer {token}"},
        json={"decision": "Returned", "comment": "   "},
    )
    assert resp.status_code == 400
    assert "comment is required" in resp.json()["detail"].lower()


def test_deadline_change_requires_reason(monkeypatch):
    consultant = _user(10, "consultant")
    monkeypatch.setattr("app.auth.fetch_user_by_id", lambda db, uid: consultant)
    token = create_access_token(consultant)

    client = TestClient(app)
    resp = client.post(
        "/api/tasks/assignments/1/deadline-change",
        headers={"Authorization": f"Bearer {token}"},
        json={"requested_deadline": "2027-01-10", "reason": "no"},
    )
    assert resp.status_code == 422
