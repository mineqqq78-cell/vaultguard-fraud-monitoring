from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from backend.app.config import get_settings
from backend.app.db import get_db
from backend.app.models import User, Role

password_hasher = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)


def issue_token(user):
    settings = get_settings()
    expires = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_minutes
    )
    return jwt.encode(
        {
            "sub": str(user.id),
            "ver": user.token_version,
            "exp": expires,
            "iat": datetime.now(timezone.utc),
        },
        settings.jwt_secret,
        algorithm="HS256",
    )


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
):
    try:
        if not credentials:
            raise ValueError()
        payload = jwt.decode(
            credentials.credentials, get_settings().jwt_secret, algorithms=["HS256"]
        )
        user = db.get(User, int(payload["sub"]))
        if not user or not user.active or payload["ver"] != user.token_version:
            raise ValueError()
        return user
    except (jwt.PyJWTError, ValueError, KeyError):
        raise HTTPException(401, "Phiên đăng nhập không hợp lệ hoặc đã hết hạn.")


def admin_user(user: User = Depends(current_user), db: Session = Depends(get_db)):
    role = db.get(Role, user.role_id)
    if not role or role.name != "admin":
        raise HTTPException(403, "Chỉ quản trị viên được thực hiện thao tác này.")
    return user


def user_view(user, db):
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "role": db.get(Role, user.role_id).name,
        "active": user.active,
    }
