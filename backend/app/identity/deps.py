from datetime import timezone

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.db import get_db
from app.identity.models import SessionRow, User, utcnow
from app.identity.security import token_id

COOKIE = "moderniza_session"
CSRF_HEADER = "x-csrf-token"


def current_session(request: Request, db: Session = Depends(get_db)) -> tuple[User, SessionRow]:
    token = request.cookies.get(COOKIE)
    if not token:
        raise HTTPException(401, "not_authenticated")
    row = db.get(SessionRow, token_id(token))
    if row is None:
        raise HTTPException(401, "not_authenticated")
    expires = row.expires_at if row.expires_at.tzinfo else row.expires_at.replace(tzinfo=timezone.utc)
    if expires <= utcnow():
        db.delete(row)
        db.commit()
        raise HTTPException(401, "not_authenticated")
    user = db.get(User, row.user_id)
    if user is None:
        raise HTTPException(401, "not_authenticated")
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        if request.headers.get(CSRF_HEADER) != row.csrf_token:
            raise HTTPException(403, "csrf")
    return user, row


def current_user(ctx: tuple[User, SessionRow] = Depends(current_session)) -> User:
    return ctx[0]


def require_roles(*roles: str):
    def checker(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(403, "forbidden")
        return user

    return checker
