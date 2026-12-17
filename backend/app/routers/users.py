"""/api/users: own profile and public profiles."""
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import schemas
from ..core.deps import get_current_user
from ..core.errors import AppError
from ..database import get_db
from ..models import Role, User
from ..services.users import clean_skills

router = APIRouter(prefix="/api/users", tags=["users"])


@router.patch("/me", response_model=schemas.ApiResponse[schemas.UserOut])
def update_me(body: schemas.UserUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    if "skills" in changes:
        changes["skills"] = clean_skills(changes["skills"])
        if user.role == Role.reviewer and not changes["skills"]:
            raise AppError(422, "VALIDATION_ERROR", "A Reviewer needs at least one skill.")
    for field, value in changes.items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return {"data": user}


@router.get("/{user_id}", response_model=schemas.ApiResponse[schemas.UserPublic])
def public_profile(user_id: UUID, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise AppError(404, "NOT_FOUND", "User not found.")
    return {"data": user}
