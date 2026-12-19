from datetime import timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from . import cache
from .config import get_settings
from .db import get_db
from .models import User, now

hasher = PasswordHasher()
bearer = HTTPBearer(auto_error=False)
TOKEN_DAYS = 7


def check_password(hashed: str, password: str) -> bool:
    try:
        return hasher.verify(hashed, password)
    except (Argon2Error, InvalidHashError):
        return False


def make_token(user: User) -> str:
    return jwt.encode({"sub": str(user.id), "v": user.token_version, "exp": now() + timedelta(days=TOKEN_DAYS)},
                      get_settings().secret_key, "HS256")


def optional_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer),
                  db: Session = Depends(get_db)) -> User | None:
    if not creds:
        return None
    try:
        data = jwt.decode(creds.credentials, get_settings().secret_key, ["HS256"])
        user = db.get(User, int(data["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
    return user if user and user.token_version == data.get("v") else None


def current_user(user: User | None = Depends(optional_user)) -> User:
    if not user:
        raise HTTPException(401, "Please log in first.")
    return user


def rate_limit(name: str, per_minute: int):
    def check(request: Request):
        ip = request.client.host if request.client else "unknown"
        if cache.hit(f"limit:{name}:{ip}", 60) > per_minute:
            raise HTTPException(429, "Too many requests. Please wait a minute and try again.")
    return Depends(check)
