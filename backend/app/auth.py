from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db

bearer_scheme = HTTPBearer(auto_error=False)


def create_access_token(user: dict[str, Any]) -> str:
    payload = {
        "sub": str(user["id"]),
        "email": user["email"],
        "role": user["role"],
        "exp": datetime.now(timezone.utc) + timedelta(hours=12),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def fetch_user_by_id(db: Session, user_id: int) -> dict[str, Any] | None:
    row = db.execute(
        text(
            """
            SELECT u.id, u.email, u.full_name, u.team_id, t.name AS team_name,
                   u.manager_id, u.can_assign_review, u.is_active,
                   r.name AS role, r.rank_order
            FROM users u
            JOIN roles r ON r.id = u.role_id
            LEFT JOIN teams t ON t.id = u.team_id
            WHERE u.id = :uid
            """
        ),
        {"uid": user_id},
    ).mappings().first()
    return dict(row) if row else None


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if not creds:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    try:
        payload = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        user_id = int(payload["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    user = fetch_user_by_id(db, user_id)
    if not user or not user["is_active"]:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Inactive or unknown user")
    return user


def can_view_user_tasks(viewer: dict[str, Any], target_user: dict[str, Any]) -> bool:
    """Enforce role-based access to a specific user's task & activity details."""
    if viewer["id"] == target_user["id"]:
        return True
    role = viewer["role"]
    if role in ("vp", "practice_head"):
        return True
    if role == "lead" and viewer["team_id"] is not None and viewer["team_id"] == target_user["team_id"]:
        return True
    if role == "senior_consultant" and viewer["can_assign_review"] and viewer["team_id"] == target_user["team_id"]:
        return True
    return False
