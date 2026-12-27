from fastapi.testclient import TestClient

from app.auth import can_view_user_tasks, create_access_token
from app.main import app


def _make_user(uid: int, role: str, team_id: int | None = None, can_assign_review: bool = False) -> dict:
    return {
        "id": uid,
        "email": f"user{uid}@practice.local",
        "full_name": f"User {uid}",
        "role": role,
        "rank_order": 5,
        "team_id": team_id,
        "team_name": f"Team {team_id}" if team_id else None,
        "manager_id": None,
        "can_assign_review": can_assign_review,
        "is_active": True,
    }


def test_rbac_member_cannot_see_another_member():
    consultant_a = _make_user(10, "consultant", team_id=1)
    consultant_b = _make_user(11, "consultant", team_id=1)
    associate_other = _make_user(12, "associate", team_id=2)

    assert can_view_user_tasks(consultant_a, consultant_a) is True
    assert can_view_user_tasks(consultant_a, consultant_b) is False
    assert can_view_user_tasks(consultant_a, associate_other) is False


def test_rbac_lead_and_delegated_sc_scope():
    lead_team1 = _make_user(3, "lead", team_id=1)
    sc_delegated = _make_user(4, "senior_consultant", team_id=1, can_assign_review=True)
    member_team1 = _make_user(10, "consultant", team_id=1)
    member_team2 = _make_user(20, "consultant", team_id=2)

    assert can_view_user_tasks(lead_team1, member_team1) is True
    assert can_view_user_tasks(lead_team1, member_team2) is False
    assert can_view_user_tasks(sc_delegated, member_team1) is True
    assert can_view_user_tasks(sc_delegated, member_team2) is False


def test_rbac_vp_and_head_see_everyone():
    vp = _make_user(1, "vp")
    head = _make_user(2, "practice_head")
    member_team2 = _make_user(20, "associate", team_id=2)

    assert can_view_user_tasks(vp, member_team2) is True
    assert can_view_user_tasks(head, member_team2) is True


def test_api_rejects_unauthenticated_and_cross_member_access(monkeypatch):
    consultant_a = _make_user(10, "consultant", team_id=1)
    consultant_b = _make_user(11, "consultant", team_id=1)

    users = {10: consultant_a, 11: consultant_b}
    monkeypatch.setattr("app.auth.fetch_user_by_id", lambda db, uid: users.get(uid))
    monkeypatch.setattr("app.routers.tree.fetch_user_by_id", lambda db, uid: users.get(uid))

    client = TestClient(app)

    # Unauthenticated -> 401
    assert client.get("/api/users/11/tasks").status_code == 401

    # Consultant A requesting Consultant B's tasks -> 403
    token_a = create_access_token(consultant_a)
    resp = client.get("/api/users/11/tasks", headers={"Authorization": f"Bearer {token_a}"})
    assert resp.status_code == 403

    # Consultant A requesting Admin endpoint -> 403
    resp_admin = client.get("/api/admin/users", headers={"Authorization": f"Bearer {token_a}"})
    assert resp_admin.status_code == 403
