from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.identity.deps import COOKIE, current_session, current_user, require_roles
from app.identity.models import Role, SessionRow, User, utcnow
from app.identity.security import new_token, token_id, verify_password

router = APIRouter(prefix="/api")


class LoginIn(BaseModel):
    username: str
    password: str


def _me(user: User, csrf: str) -> dict:
    return {
        "username": user.username,
        "role": user.role,
        "backup_notice_pending": user.backup_notice_ack_at is None,
        "csrf_token": csrf,
    }


@router.post("/auth/login")
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    settings = get_settings()
    user = db.scalar(select(User).where(User.username == body.username))
    if not verify_password(user.password_hash if user else None, body.password):
        raise HTTPException(401, "invalid_credentials")
    token, csrf = new_token(), new_token()
    db.add(SessionRow(
        id=token_id(token), user_id=user.id, csrf_token=csrf,
        expires_at=utcnow() + timedelta(minutes=settings.session_ttl_minutes),
    ))
    db.commit()
    response.set_cookie(
        COOKIE, token, httponly=True, samesite="lax", secure=settings.cookie_secure,
        max_age=settings.session_ttl_minutes * 60, path="/",
    )
    return _me(user, csrf)


@router.post("/auth/logout", status_code=204)
def logout(response: Response, ctx=Depends(current_session), db: Session = Depends(get_db)):
    db.delete(ctx[1])
    db.commit()
    response.delete_cookie(COOKIE, path="/")


@router.get("/auth/me")
def me(ctx=Depends(current_session)):
    return _me(ctx[0], ctx[1].csrf_token)


@router.post("/auth/backup-notice/ack", status_code=204)
def ack_backup_notice(ctx=Depends(current_session), db: Session = Depends(get_db)):
    user = db.get(User, ctx[0].id)
    if user.backup_notice_ack_at is None:
        user.backup_notice_ack_at = utcnow()
        db.commit()


@router.get("/admin/ping")
def restricted_example(user: User = Depends(require_roles(Role.TECH_LEAD, Role.MANAGER))):
    """Rota restrita de exemplo (INV-16): so Tech Lead e Gestor."""
    return {"ok": True, "role": user.role}
