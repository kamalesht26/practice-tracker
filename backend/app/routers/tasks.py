from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth import can_view_user_tasks, fetch_user_by_id, get_current_user
from app.database import get_db
from app.services.audit import log_audit
from app.services.notifications import notify_assignment, notify_lead_on_submission_or_completion

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def can_create_or_review(user: dict) -> bool:
    role = user["role"]
    if role in ("vp", "practice_head", "lead"):
        return True
    return role == "senior_consultant" and bool(user.get("can_assign_review"))


class CreateTaskRequest(BaseModel):
    title: str = Field(min_length=2)
    task_type: str = Field(min_length=2)
    description: str | None = None
    priority: Literal["low", "medium", "high"] = "medium"
    required_evidence: str | None = None
    deadline: date
    assignee_ids: list[int] = Field(default_factory=list)
    team_id: int | None = None


class TransitionRequest(BaseModel):
    new_status: Literal["Acknowledged", "In Progress", "Submitted"]
    note: str | None = None
    evidence_url: str | None = None


class ReviewTaskRequest(BaseModel):
    decision: Literal["Completed", "Returned"]
    comment: str | None = None


class DeadlineChangeRequestBody(BaseModel):
    requested_deadline: date
    reason: str = Field(min_length=3)


class ReviewDeadlineRequestBody(BaseModel):
    decision: Literal["Approved", "Rejected"]
    comment: str | None = None


@router.post("", status_code=status.HTTP_201_CREATED)
def create_task(
    body: CreateTaskRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not can_create_or_review(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not permitted to create tasks")

    target_ids = list(dict.fromkeys(body.assignee_ids))
    if body.team_id is not None:
        if current_user["role"] in ("lead", "senior_consultant") and current_user["team_id"] != body.team_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot assign tasks to another team")
        team_members = db.execute(
            text(
                """
                SELECT u.id FROM users u
                JOIN roles r ON r.id = u.role_id
                WHERE u.team_id = :tid AND u.is_active = TRUE AND r.name <> 'admin'
                """
            ),
            {"tid": body.team_id},
        ).scalars().all()
        target_ids = list(dict.fromkeys([*target_ids, *team_members]))

    if not target_ids:
        raise HTTPException(status_code=400, detail="Provide at least one assignee_id or a team_id with active members")

    task_id = db.execute(
        text(
            """
            INSERT INTO tasks (title, task_type, description, priority, required_evidence, deadline, team_id, created_by)
            VALUES (:title, :task_type, :description, :priority, :required_evidence, :deadline, :team_id, :created_by)
            RETURNING id
            """
        ),
        {
            "title": body.title.strip(),
            "task_type": body.task_type.strip(),
            "description": body.description,
            "priority": body.priority,
            "required_evidence": body.required_evidence,
            "deadline": body.deadline,
            "team_id": body.team_id or current_user.get("team_id"),
            "created_by": current_user["id"],
        },
    ).scalar()

    assignment_ids: list[int] = []
    for uid in target_ids:
        aid = db.execute(
            text(
                """
                INSERT INTO task_assignments (task_id, assignee_id, status)
                VALUES (:task_id, :assignee_id, 'Assigned')
                RETURNING id
                """
            ),
            {"task_id": task_id, "assignee_id": uid},
        ).scalar()
        assignment_ids.append(aid)
        db.execute(
            text(
                """
                INSERT INTO status_updates (assignment_id, author_id, old_status, new_status, note)
                VALUES (:aid, :uid, NULL, 'Assigned', 'Task assigned')
                """
            ),
            {"aid": aid, "uid": current_user["id"]},
        )

    log_audit(
        db,
        actor_id=current_user["id"],
        entity_type="task",
        entity_id=task_id,
        action="created",
        new_value={"title": body.title, "deadline": str(body.deadline), "assignees": target_ids},
    )
    db.commit()

    for uid, aid in zip(target_ids, assignment_ids):
        assignee = fetch_user_by_id(db, uid)
        if assignee:
            notify_assignment(db, aid, task_id, body.title.strip(), body.deadline, assignee)

    return {"task_id": task_id, "assignment_ids": assignment_ids}


@router.get("/assignable-users")
def list_assignable_users(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    if not can_create_or_review(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not permitted")
    if current_user["role"] in ("vp", "practice_head"):
        rows = db.execute(
            text(
                """
                SELECT u.id, u.full_name, u.email, r.name AS role, u.team_id, t.name AS team_name
                FROM users u JOIN roles r ON r.id = u.role_id LEFT JOIN teams t ON t.id = u.team_id
                WHERE u.is_active = TRUE AND r.name <> 'admin'
                ORDER BY t.name NULLS LAST, u.full_name
                """
            )
        ).mappings().all()
    else:
        rows = db.execute(
            text(
                """
                SELECT u.id, u.full_name, u.email, r.name AS role, u.team_id, t.name AS team_name
                FROM users u JOIN roles r ON r.id = u.role_id LEFT JOIN teams t ON t.id = u.team_id
                WHERE u.is_active = TRUE AND u.team_id = :tid AND r.name <> 'admin'
                ORDER BY u.full_name
                """
            ),
            {"tid": current_user["team_id"]},
        ).mappings().all()
    return [dict(r) for r in rows]


@router.get("/my")
def my_tasks(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.execute(
        text(
            """
            SELECT v.assignment_id, v.task_id, v.title, v.task_type, v.priority, v.deadline,
                   v.status, v.is_overdue, v.is_due_soon, v.submitted_at, v.completed_at,
                   t.description, t.required_evidence, ta.evidence_url, ta.review_comment
            FROM v_task_assignments v
            JOIN tasks t ON t.id = v.task_id
            JOIN task_assignments ta ON ta.id = v.assignment_id
            WHERE v.assignee_id = :uid
            ORDER BY v.is_overdue DESC, v.deadline ASC
            """
        ),
        {"uid": current_user["id"]},
    ).mappings().all()
    return [dict(r) for r in rows]


@router.get("/team")
def team_tasks(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    if not can_create_or_review(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not permitted to view team tasks")

    team_filter = "" if current_user["role"] in ("vp", "practice_head") else "WHERE u.team_id = :tid"
    params = {} if current_user["role"] in ("vp", "practice_head") else {"tid": current_user["team_id"]}

    rows = db.execute(
        text(
            f"""
            SELECT v.assignment_id, v.task_id, v.title, v.task_type, v.priority, v.deadline,
                   v.status, v.is_overdue, v.is_due_soon, v.submitted_at, v.completed_at,
                   u.id AS assignee_id, u.full_name AS assignee_name, t.name AS team_name
            FROM v_task_assignments v
            JOIN users u ON u.id = v.assignee_id
            LEFT JOIN teams t ON t.id = u.team_id
            {team_filter}
            ORDER BY v.is_overdue DESC, v.deadline ASC
            """
        ),
        params,
    ).mappings().all()
    return [dict(r) for r in rows]


@router.get("/pending-review")
def pending_review(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    if not can_create_or_review(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not permitted to review tasks")

    team_filter = "" if current_user["role"] in ("vp", "practice_head") else "AND u.team_id = :tid"
    params = {} if current_user["role"] in ("vp", "practice_head") else {"tid": current_user["team_id"]}

    submissions = db.execute(
        text(
            f"""
            SELECT v.assignment_id, v.task_id, v.title, v.task_type, v.priority, v.deadline,
                   v.status, v.submitted_at, ta.evidence_url,
                   u.id AS assignee_id, u.full_name AS assignee_name, t.name AS team_name
            FROM v_task_assignments v
            JOIN task_assignments ta ON ta.id = v.assignment_id
            JOIN users u ON u.id = v.assignee_id
            LEFT JOIN teams t ON t.id = u.team_id
            WHERE v.status = 'Submitted' {team_filter}
            ORDER BY v.submitted_at ASC
            """
        ),
        params,
    ).mappings().all()

    deadline_reqs = db.execute(
        text(
            f"""
            SELECT dcr.id, dcr.assignment_id, dcr.current_deadline, dcr.requested_deadline,
                   dcr.reason, dcr.created_at, tk.title AS task_title,
                   u.full_name AS requester_name, t.name AS team_name
            FROM deadline_change_requests dcr
            JOIN task_assignments ta ON ta.id = dcr.assignment_id
            JOIN tasks tk ON tk.id = ta.task_id
            JOIN users u ON u.id = dcr.requested_by
            LEFT JOIN teams t ON t.id = u.team_id
            WHERE dcr.status = 'Pending' {team_filter}
            ORDER BY dcr.created_at ASC
            """
        ),
        params,
    ).mappings().all()

    return {
        "submissions": [dict(r) for r in submissions],
        "deadline_requests": [dict(r) for r in deadline_reqs],
    }


@router.get("/assignments/{assignment_id}/history")
def assignment_history(
    assignment_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.execute(
        text("SELECT assignee_id FROM task_assignments WHERE id = :aid"),
        {"aid": assignment_id},
    ).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Assignment not found")
    target = fetch_user_by_id(db, row["assignee_id"])
    if not target or not can_view_user_tasks(current_user, target):
        raise HTTPException(status_code=403, detail="Not permitted")

    updates = db.execute(
        text(
            """
            SELECT su.id, su.old_status, su.new_status, su.note, su.created_at, u.full_name AS author_name
            FROM status_updates su
            JOIN users u ON u.id = su.author_id
            WHERE su.assignment_id = :aid
            ORDER BY su.created_at DESC
            """
        ),
        {"aid": assignment_id},
    ).mappings().all()
    return [dict(u) for u in updates]


@router.post("/assignments/{assignment_id}/transition")
def transition_assignment(
    assignment_id: int,
    body: TransitionRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.execute(
        text("SELECT id, assignee_id, status FROM task_assignments WHERE id = :aid"),
        {"aid": assignment_id},
    ).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if row["assignee_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only the assignee can update their task progress")

    old_status = row["status"]
    if old_status == "Completed":
        raise HTTPException(status_code=400, detail="Completed tasks cannot be modified")

    db.execute(
        text(
            """
            UPDATE task_assignments
            SET status = :new_status,
                evidence_url = COALESCE(:evidence_url, evidence_url),
                acknowledged_at = CASE WHEN :new_status = 'Acknowledged' AND acknowledged_at IS NULL THEN NOW() ELSE acknowledged_at END,
                submitted_at = CASE WHEN :new_status = 'Submitted' THEN NOW() ELSE submitted_at END,
                updated_at = NOW()
            WHERE id = :aid
            """
        ),
        {"new_status": body.new_status, "evidence_url": body.evidence_url, "aid": assignment_id},
    )
    db.execute(
        text(
            """
            INSERT INTO status_updates (assignment_id, author_id, old_status, new_status, note)
            VALUES (:aid, :uid, :old_s, :new_s, :note)
            """
        ),
        {"aid": assignment_id, "uid": current_user["id"], "old_s": old_status, "new_s": body.new_status, "note": body.note},
    )
    log_audit(
        db,
        actor_id=current_user["id"],
        entity_type="task_assignment",
        entity_id=assignment_id,
        action="status_changed",
        old_value={"status": old_status},
        new_value={"status": body.new_status, "evidence_url": body.evidence_url},
        reason=body.note,
    )
    db.commit()

    if body.new_status == "Submitted":
        info = db.execute(
            text(
                """
                SELECT t.id AS task_id, t.title, tm.lead_id, u.manager_id
                FROM task_assignments ta
                JOIN tasks t ON t.id = ta.task_id
                JOIN users u ON u.id = ta.assignee_id
                LEFT JOIN teams tm ON tm.id = u.team_id
                WHERE ta.id = :aid
                """
            ),
            {"aid": assignment_id},
        ).mappings().first()
        if info:
            lead_id = info["lead_id"] or info["manager_id"]
            lead = fetch_user_by_id(db, lead_id) if lead_id else None
            if lead:
                notify_lead_on_submission_or_completion(
                    db, assignment_id, info["task_id"], info["title"], "Submitted", current_user["full_name"], lead
                )

    return {"assignment_id": assignment_id, "status": body.new_status}


@router.post("/assignments/{assignment_id}/review")
def review_assignment(
    assignment_id: int,
    body: ReviewTaskRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not can_create_or_review(current_user):
        raise HTTPException(status_code=403, detail="Not permitted to review tasks")
    if body.decision == "Returned" and not (body.comment and body.comment.strip()):
        raise HTTPException(status_code=400, detail="A comment is required when returning a task")

    row = db.execute(
        text("SELECT id, assignee_id, status FROM task_assignments WHERE id = :aid"),
        {"aid": assignment_id},
    ).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Assignment not found")

    target = fetch_user_by_id(db, row["assignee_id"])
    if not target or not can_view_user_tasks(current_user, target):
        raise HTTPException(status_code=403, detail="Cannot review tasks outside your scope")
    if row["status"] != "Submitted":
        raise HTTPException(status_code=400, detail="Only Submitted tasks can be reviewed")

    db.execute(
        text(
            """
            UPDATE task_assignments
            SET status = :decision,
                reviewed_by = :reviewer,
                review_comment = :comment,
                completed_at = CASE WHEN :decision = 'Completed' THEN NOW() ELSE NULL END,
                updated_at = NOW()
            WHERE id = :aid
            """
        ),
        {"decision": body.decision, "reviewer": current_user["id"], "comment": body.comment, "aid": assignment_id},
    )
    db.execute(
        text(
            """
            INSERT INTO status_updates (assignment_id, author_id, old_status, new_status, note)
            VALUES (:aid, :uid, 'Submitted', :new_s, :note)
            """
        ),
        {"aid": assignment_id, "uid": current_user["id"], "new_s": body.decision, "note": body.comment},
    )
    log_audit(
        db,
        actor_id=current_user["id"],
        entity_type="task_assignment",
        entity_id=assignment_id,
        action="reviewed",
        old_value={"status": "Submitted"},
        new_value={"status": body.decision},
        reason=body.comment,
    )
    db.commit()

    if body.decision == "Completed":
        info = db.execute(
            text(
                """
                SELECT t.id AS task_id, t.title, tm.lead_id, u.manager_id
                FROM task_assignments ta
                JOIN tasks t ON t.id = ta.task_id
                JOIN users u ON u.id = ta.assignee_id
                LEFT JOIN teams tm ON tm.id = u.team_id
                WHERE ta.id = :aid
                """
            ),
            {"aid": assignment_id},
        ).mappings().first()
        if info:
            lead_id = info["lead_id"] or info["manager_id"]
            lead = fetch_user_by_id(db, lead_id) if lead_id else None
            if lead:
                notify_lead_on_submission_or_completion(
                    db, assignment_id, info["task_id"], info["title"], "Completed", target["full_name"], lead
                )

    return {"assignment_id": assignment_id, "status": body.decision}


@router.post("/assignments/{assignment_id}/deadline-change", status_code=status.HTTP_201_CREATED)
def request_deadline_change(
    assignment_id: int,
    body: DeadlineChangeRequestBody,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.execute(
        text(
            """
            SELECT ta.id, ta.assignee_id, COALESCE(ta.effective_deadline, t.deadline) AS current_deadline
            FROM task_assignments ta
            JOIN tasks t ON t.id = ta.task_id
            WHERE ta.id = :aid
            """
        ),
        {"aid": assignment_id},
    ).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if row["assignee_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only the assignee can request a deadline change")

    req_id = db.execute(
        text(
            """
            INSERT INTO deadline_change_requests (assignment_id, requested_by, current_deadline, requested_deadline, reason)
            VALUES (:aid, :uid, :curr_d, :req_d, :reason)
            RETURNING id
            """
        ),
        {
            "aid": assignment_id,
            "uid": current_user["id"],
            "curr_d": row["current_deadline"],
            "req_d": body.requested_deadline,
            "reason": body.reason.strip(),
        },
    ).scalar()

    log_audit(
        db,
        actor_id=current_user["id"],
        entity_type="deadline_change_request",
        entity_id=req_id,
        action="requested",
        old_value={"deadline": str(row["current_deadline"])},
        new_value={"requested_deadline": str(body.requested_deadline)},
        reason=body.reason.strip(),
    )
    db.commit()
    return {"request_id": req_id, "status": "Pending"}


@router.post("/deadline-requests/{request_id}/review")
def review_deadline_change(
    request_id: int,
    body: ReviewDeadlineRequestBody,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user["role"] not in ("vp", "practice_head", "lead"):
        raise HTTPException(status_code=403, detail="Only a Lead, Practice Head, or VP can approve deadline changes")

    req = db.execute(
        text(
            """
            SELECT dcr.id, dcr.assignment_id, dcr.requested_by, dcr.current_deadline, dcr.requested_deadline, dcr.status
            FROM deadline_change_requests dcr
            WHERE dcr.id = :rid
            """
        ),
        {"rid": request_id},
    ).mappings().first()
    if not req:
        raise HTTPException(status_code=404, detail="Deadline change request not found")
    if req["status"] != "Pending":
        raise HTTPException(status_code=400, detail="Request already reviewed")

    target = fetch_user_by_id(db, req["requested_by"])
    if not target or not can_view_user_tasks(current_user, target):
        raise HTTPException(status_code=403, detail="Cannot review requests outside your scope")

    db.execute(
        text(
            """
            UPDATE deadline_change_requests
            SET status = :decision, reviewed_by = :uid, review_comment = :comment, reviewed_at = NOW()
            WHERE id = :rid
            """
        ),
        {"decision": body.decision, "uid": current_user["id"], "comment": body.comment, "rid": request_id},
    )

    if body.decision == "Approved":
        db.execute(
            text("UPDATE task_assignments SET effective_deadline = :new_d, updated_at = NOW() WHERE id = :aid"),
            {"new_d": req["requested_deadline"], "aid": req["assignment_id"]},
        )

    log_audit(
        db,
        actor_id=current_user["id"],
        entity_type="deadline_change_request",
        entity_id=request_id,
        action=body.decision.lower(),
        old_value={"deadline": str(req["current_deadline"])},
        new_value={"deadline": str(req["requested_deadline"])},
        reason=body.comment,
    )
    db.commit()
    return {"request_id": request_id, "status": body.decision}
