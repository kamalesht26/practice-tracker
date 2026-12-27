from app.services.notifications import _parse_offsets, send_once


class _FakeResult:
    def __init__(self, val):
        self._val = val

    def scalar(self):
        return self._val


class _FakeDB:
    def __init__(self):
        self.sent_keys: dict[str, str] = {}

    def execute(self, stmt, params=None):
        sql = str(stmt)
        params = params or {}
        if "SELECT status FROM notifications" in sql:
            return _FakeResult(self.sent_keys.get(params["rk"]))
        if "INSERT INTO notifications" in sql:
            self.sent_keys[params["rk"]] = params["st"]
            return _FakeResult(1)
        if "UPDATE notifications" in sql:
            self.sent_keys[params["rk"]] = params["st"]
            return _FakeResult(1)
        return _FakeResult(None)

    def commit(self):
        pass


def test_parse_offsets():
    assert _parse_offsets() == [3, 1, 0]


def test_send_once_never_sends_same_reminder_twice(monkeypatch):
    sent_calls = []
    monkeypatch.setattr("app.services.notifications.send_email", lambda to, subj, body: sent_calls.append(to) or True)

    db = _FakeDB()
    first = send_once(
        db,
        user_id=1,
        task_id=10,
        reminder_key="due_3d:1:2026-12-30",
        to_email="db.c1@practice.local",
        subject="Due in 3 days",
        body_html="<p>Hi</p>",
    )
    second = send_once(
        db,
        user_id=1,
        task_id=10,
        reminder_key="due_3d:1:2026-12-30",
        to_email="db.c1@practice.local",
        subject="Due in 3 days",
        body_html="<p>Hi</p>",
    )

    assert first is True
    assert second is False
    assert len(sent_calls) == 1
