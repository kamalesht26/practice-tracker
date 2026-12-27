from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth import can_view_user_tasks, fetch_user_by_id, get_current_user
from app.database import get_db
from app.services.hierarchy import build_org_tree

router = APIRouter(prefix="/api", tags=["hierarchy"])


@router.get("/tree")
def get_tree(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"viewer": current_user, "tree": build_org_tree(db, current_user)}


@router.get("/users/{user_id}/tasks")
def get_user_tasks(
    user_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target = fetch_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if not can_view_user_tasks(current_user, target):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have permission to view this user's tasks")

    rows = db.execute(
        text(
            """
            SELECT assignment_id, task_id, title, task_type, priority, deadline,
                   status, is_overdue, is_due_soon, submitted_at, completed_at
            FROM v_task_assignments
            WHERE assignee_id = :uid
            ORDER BY is_overdue DESC, deadline ASC
            """
        ),
        {"uid": user_id},
    ).mappings().all()
    return {"user": target, "tasks": [dict(r) for r in rows]}
