from sqlalchemy import select
from sqlalchemy.orm import Session

from app.identity.models import Role, User
from app.identity.security import hash_password


def seed_users(db: Session, spec: str) -> int:
    """Cria usuarios de 'usuario:papel:senha;...' que ainda nao existem."""
    valid = {r.value for r in Role}
    created = 0
    for item in filter(None, (s.strip() for s in spec.split(";"))):
        parts = item.split(":", 2)
        if len(parts) != 3 or parts[1] not in valid or not parts[0] or not parts[2]:
            raise ValueError(f"entrada de usuario invalida: {parts[0] if parts else item!r}")
        username, role, password = parts
        if db.scalar(select(User).where(User.username == username)) is None:
            db.add(User(username=username, role=role, password_hash=hash_password(password)))
            created += 1
    db.commit()
    return created
