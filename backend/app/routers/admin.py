import csv
import io

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.services.notifications import run_reminder_cycle

router = APIRouter(prefix="/api/admin", tags=["admin"])


def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return current_user


class CreateUserRequest(BaseModel):
    email: str
    full_name: str
    role: str
    team_name: str | None = None
    manager_email: str | None = None
    can_assign_review: bool = False


class CreateTeamRequest(BaseModel):
    name: str


@router.get("/users")
def list_users(_: dict = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.execute(
        text(
            """
            SELECT u.id, u.email, u.full_name, r.name AS role, t.name AS team_name,
                   m.email AS manager_email, u.can_assign_review, u.is_active
            FROM users u
            JOIN roles r ON r.id = u.role_id
            LEFT JOIN teams t ON t.id = u.team_id
            LEFT JOIN users m ON m.id = u.manager_id
            ORDER BY r.rank_order, u.full_name
            """
        )
    ).mappings().all()
    return [dict(r) for r in rows]


@router.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(body: CreateUserRequest, _: dict = Depends(require_admin), db: Session = Depends(get_db)):
    role_id = db.execute(text("SELECT id FROM roles WHERE name = :r"), {"r": body.role}).scalar()
    if not role_id:
        raise HTTPException(status_code=400, detail=f"Invalid role: {body.role}")

    team_id = None
    if body.team_name:
        team_id = db.execute(text("SELECT id FROM teams WHERE name = :t"), {"t": body.team_name}).scalar()
        if not team_id:
            raise HTTPException(status_code=400, detail=f"Unknown team: {body.team_name}")

    manager_id = None
    if body.manager_email:
        manager_id = db.execute(text("SELECT id FROM users WHERE LOWER(email) = LOWER(:e)"), {"e": body.manager_email}).scalar()
        if not manager_id:
            raise HTTPException(status_code=400, detail=f"Unknown manager: {body.manager_email}")

    try:
        uid = db.execute(
            text(
                """
                INSERT INTO users (email, full_name, role_id, team_id, manager_id, can_assign_review)
                VALUES (:email, :full_name, :role_id, :team_id, :manager_id, :can_assign_review)
                RETURNING id
                """
            ),
            {
                "email": body.email.strip().lower(),
                "full_name": body.full_name.strip(),
                "role_id": role_id,
                "team_id": team_id,
                "manager_id": manager_id,
                "can_assign_review": body.can_assign_review,
            },
        ).scalar()
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Could not create user: {exc}")
    return {"id": uid}


@router.get("/teams")
def list_teams(_: dict = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.execute(text("SELECT id, name, lead_id FROM teams ORDER BY name")).mappings().all()
    return [dict(r) for r in rows]


@router.post("/teams", status_code=status.HTTP_201_CREATED)
def create_team(body: CreateTeamRequest, _: dict = Depends(require_admin), db: Session = Depends(get_db)):
    tid = db.execute(
        text("INSERT INTO teams (name) VALUES (:name) ON CONFLICT (name) DO NOTHING RETURNING id"),
        {"name": body.name.strip()},
    ).scalar()
    db.commit()
    if not tid:
        raise HTTPException(status_code=400, detail="Team already exists")
    return {"id": tid, "name": body.name.strip()}


@router.post("/users/import-csv")
async def import_users_csv(
    file: UploadFile = File(...),
    _: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Validate all rows before inserting anything.
    Expected CSV headers: email,full_name,role,team,manager_email
    """
    raw = (await file.read()).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(raw))
    required = {"email", "full_name", "role"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise HTTPException(status_code=400, detail="CSV must include headers: email, full_name, role")

    roles = {r["name"]: r["id"] for r in db.execute(text("SELECT id, name FROM roles")).mappings().all()}
    teams = {t["name"]: t["id"] for t in db.execute(text("SELECT id, name FROM teams")).mappings().all()}
    existing_emails = {e.lower() for e in db.execute(text("SELECT email FROM users")).scalars().all()}

    rows = list(reader)
    errors: list[dict] = []
    seen_in_file: set[str] = set()

    for idx, row in enumerate(rows, start=2):
        email = (row.get("email") or "").strip().lower()
        name = (row.get("full_name") or "").strip()
        role = (row.get("role") or "").strip()
        team = (row.get("team") or "").strip()
        if not email or "@" not in email:
            errors.append({"row": idx, "error": "Invalid or missing email"})
        elif email in existing_emails or email in seen_in_file:
            errors.append({"row": idx, "error": f"Duplicate email: {email}"})
        if not name:
            errors.append({"row": idx, "error": "Missing full_name"})
        if role not in roles:
            errors.append({"row": idx, "error": f"Unknown role: {role}"})
        if team and team not in teams:
            errors.append({"row": idx, "error": f"Unknown team: {team}"})
        seen_in_file.add(email)

    if errors:
        raise HTTPException(status_code=422, detail={"message": "Validation failed", "errors": errors})

    # Insert users first without manager_id, then link manager_id
    for row in rows:
        email = row["email"].strip().lower()
        team = (row.get("team") or "").strip()
        db.execute(
            text(
                """
                INSERT INTO users (email, full_name, role_id, team_id)
                VALUES (:email, :name, :role_id, :team_id)
                """
            ),
            {
                "email": email,
                "name": row["full_name"].strip(),
                "role_id": roles[row["role"].strip()],
                "team_id": teams[team] if team else None,
            },
        )

    for row in rows:
        manager_email = (row.get("manager_email") or "").strip().lower()
        if manager_email:
            email = row["email"].strip().lower()
            if manager_email == email:
                db.rollback()
                raise HTTPException(status_code=422, detail={"message": "Self-manager is not allowed", "email": email})
            mgr_id = db.execute(text("SELECT id FROM users WHERE LOWER(email) = :e"), {"e": manager_email}).scalar()
            if not mgr_id:
                db.rollback()
                raise HTTPException(status_code=422, detail={"message": f"Unknown manager_email: {manager_email}"})
            db.execute(text("UPDATE users SET manager_id = :mid WHERE email = :e"), {"mid": mgr_id, "e": email})

    db.commit()
    return {"imported": len(rows)}


@router.get("/notifications")
def list_notifications(_: dict = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.execute(
        text(
            """
            SELECT n.id, u.email AS recipient, n.reminder_key, n.channel, n.subject, n.status, n.sent_at
            FROM notifications n
            JOIN users u ON u.id = n.user_id
            ORDER BY n.sent_at DESC
            LIMIT 100
            """
        )
    ).mappings().all()
    return [dict(r) for r in rows]


@router.post("/notifications/run")
def trigger_reminders(_: dict = Depends(require_admin), db: Session = Depends(get_db)):
    return run_reminder_cycle(db)
