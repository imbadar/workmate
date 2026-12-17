"""/api/auth: register, login, current user."""
import hmac

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, undefer

from .. import schemas
from ..core import config
from ..core.deps import get_current_user
from ..core.errors import AppError
from ..core.rate_limit import limit_auth
from ..core.security import create_token, hash_password, verify_password
from ..database import get_db
from ..models import Role, User
from ..services.users import clean_skills

router = APIRouter(prefix="/api/auth", tags=["auth"])

EMAIL_TAKEN = AppError(409, "EMAIL_TAKEN", "This email is already registered.")


def token_response(user: User) -> dict:
    return {"data": {"token": create_token(user.id), "user": user}}


@router.post("/register", status_code=201, response_model=schemas.ApiResponse[schemas.TokenOut],
             dependencies=[Depends(limit_auth)])
def register(body: schemas.RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    skills = clean_skills(body.skills)
    if body.role == Role.reviewer:
        given = (body.invite_code or "").encode()
        if not hmac.compare_digest(given, config.REVIEWER_INVITE_CODE.encode()):
            raise AppError(403, "BAD_INVITE", "The Reviewer invite code is wrong.")
        if not skills:
            raise AppError(422, "VALIDATION_ERROR", "A Reviewer needs at least one skill.")
    if db.scalar(select(User.id).where(User.email == email)):
        raise EMAIL_TAKEN

    user = User(full_name=body.full_name, email=email, password_hash=hash_password(body.password),
                role=body.role, skills=skills, hourly_rate=body.hourly_rate)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two sign-ups with the same email at the same moment
        db.rollback()
        raise EMAIL_TAKEN
    db.refresh(user)
    return token_response(user)


@router.post("/login", response_model=schemas.ApiResponse[schemas.TokenOut], dependencies=[Depends(limit_auth)])
def login(body: schemas.LoginIn, db: Session = Depends(get_db)):
    query = select(User).options(undefer(User.password_hash)).where(User.email == body.email.lower())
    user = db.scalar(query)
    if not user or not verify_password(body.password, user.password_hash):
        raise AppError(401, "INVALID_CREDENTIALS", "Wrong email or password.")
    return token_response(user)


@router.get("/me", response_model=schemas.ApiResponse[schemas.UserOut])
def me(user: User = Depends(get_current_user)):
    return {"data": user}
