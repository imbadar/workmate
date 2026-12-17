"""authenticate and authorize(roles) from the design, written as FastAPI dependencies."""
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Role, User
from .errors import AppError
from .security import read_token

bearer = HTTPBearer(auto_error=False)


def get_current_user(request: Request,
                     credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
                     db: Session = Depends(get_db)) -> User:
    user_id = read_token(credentials.credentials) if credentials else None
    user = db.get(User, user_id) if user_id else None
    if not user:
        raise AppError(401, "UNAUTHENTICATED", "Log in to continue.")
    request.state.user_id = user.id
    return user


def require_roles(*roles: Role):
    def check(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise AppError(403, "FORBIDDEN", "Your role is not allowed to do this.")
        return user
    return check
