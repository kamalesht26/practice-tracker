from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth import create_access_token, get_current_user
from app.config import settings
from app.database import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])


class DevLoginRequest(BaseModel):
    email: str


@router.get("/me")
def get_me(current_user: dict = Depends(get_current_user)):
    return current_user


@router.get("/dev-users")
def list_dev_users(db: Session = Depends(get_db)):
    if not settings.dev_auth_enabled:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dev auth disabled")
    rows = db.execute(
        text(
            """
            SELECT u.id, u.email, u.full_name, r.name AS role, t.name AS team_name
            FROM users u
            JOIN roles r ON r.id = u.role_id
            LEFT JOIN teams t ON t.id = u.team_id
            WHERE u.is_active = TRUE
            ORDER BY r.rank_order, u.full_name
            """
        )
    ).mappings().all()
    return [dict(r) for r in rows]


@router.post("/dev-login")
def dev_login(body: DevLoginRequest, db: Session = Depends(get_db)):
    if not settings.dev_auth_enabled:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dev auth disabled")
    user = db.execute(
        text(
            """
            SELECT u.id, u.email, u.full_name, u.team_id, t.name AS team_name,
                   u.manager_id, u.can_assign_review, u.is_active,
                   r.name AS role, r.rank_order
            FROM users u
            JOIN roles r ON r.id = u.role_id
            LEFT JOIN teams t ON t.id = u.team_id
            WHERE LOWER(u.email) = LOWER(:email) AND u.is_active = TRUE
            """
        ),
        {"email": body.email.strip()},
    ).mappings().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user_dict = dict(user)
    return {"access_token": create_access_token(user_dict), "token_type": "bearer", "user": user_dict}


@router.get("/entra/login")
def entra_login():
    if not settings.entra_tenant_id or not settings.entra_client_id:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Entra ID is not configured")
    params = urlencode(
        {
            "client_id": settings.entra_client_id,
            "response_type": "code",
            "redirect_uri": settings.entra_redirect_uri,
            "response_mode": "query",
            "scope": "openid profile email User.Read",
        }
    )
    return RedirectResponse(f"https://login.microsoftonline.com/{settings.entra_tenant_id}/oauth2/v2.0/authorize?{params}")


@router.get("/entra/callback")
async def entra_callback(code: str, db: Session = Depends(get_db)):
    if not settings.entra_tenant_id or not settings.entra_client_id or not settings.entra_client_secret:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Entra ID is not configured")

    token_url = f"https://login.microsoftonline.com/{settings.entra_tenant_id}/oauth2/v2.0/token"
    async with httpx.AsyncClient() as client:
        token_resp = await client.post(
            token_url,
            data={
                "client_id": settings.entra_client_id,
                "client_secret": settings.entra_client_secret,
                "code": code,
                "redirect_uri": settings.entra_redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        if token_resp.status_code != 200:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Entra token exchange failed")
        access_token = token_resp.json().get("access_token")
        me_resp = await client.get(
            "https://graph.microsoft.com/v1.0/me",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if me_resp.status_code != 200:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Failed to fetch Microsoft profile")
        profile = me_resp.json()

    email = (profile.get("mail") or profile.get("userPrincipalName") or "").lower()
    oid = profile.get("id")
    user = db.execute(
        text(
            """
            SELECT u.id, u.email, u.full_name, u.team_id, t.name AS team_name,
                   u.manager_id, u.can_assign_review, u.is_active,
                   r.name AS role, r.rank_order
            FROM users u
            JOIN roles r ON r.id = u.role_id
            LEFT JOIN teams t ON t.id = u.team_id
            WHERE (u.entra_oid = :oid OR LOWER(u.email) = :email) AND u.is_active = TRUE
            """
        ),
        {"oid": oid, "email": email},
    ).mappings().first()

    if not user:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account not provisioned in Practice Tracker")

    db.execute(text("UPDATE users SET entra_oid = :oid WHERE id = :uid AND entra_oid IS NULL"), {"oid": oid, "uid": user["id"]})
    db.commit()

    jwt_token = create_access_token(dict(user))
    return RedirectResponse(f"{settings.frontend_url}/#token={jwt_token}")
