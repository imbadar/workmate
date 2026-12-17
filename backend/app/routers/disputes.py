"""/api/disputes: case files, statements, taking a case and the verdict."""
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from .. import schemas
from ..core.deps import get_current_user, require_roles
from ..core.errors import AppError
from ..database import get_db
from ..models import Decision, Dispute, DisputeStatus, Milestone, Project, Role, User
from ..services.disputes import execute_verdict
from ..services.wallet import lock_rows

router = APIRouter(prefix="/api/disputes", tags=["disputes"])
reviewer_only = require_roles(Role.reviewer)


def can_see(dispute: Dispute, user: User) -> bool:
    if user.id in (dispute.client_id, dispute.freelancer_id, dispute.reviewer_id):
        return True
    # Any Reviewer may open a case nobody has taken yet, so they can decide whether to take it
    return user.role == Role.reviewer and dispute.reviewer_id is None


def load_dispute(db: Session, dispute_id: UUID) -> Dispute:
    dispute = db.get(Dispute, dispute_id)
    if not dispute:
        raise AppError(404, "NOT_FOUND", "Dispute not found.")
    return dispute


def lock_case(db: Session, dispute_id: UUID) -> Dispute:
    """Lock the project first (same order as the step workflow), then the dispute."""
    dispute = load_dispute(db, dispute_id)
    lock_rows(db, Project, dispute.project_id)
    return lock_rows(db, Dispute, dispute_id)[dispute_id]


@router.get("", response_model=schemas.Page[schemas.DisputeOut])
def my_disputes(status: DisputeStatus | None = None, page: int = Query(1, ge=1),
                limit: int = Query(10, ge=1, le=50), user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    if user.role == Role.client:
        mine = Dispute.client_id == user.id
    elif user.role == Role.freelancer:
        mine = Dispute.freelancer_id == user.id
    else:  # own cases plus the queue nobody has taken
        mine = or_(Dispute.reviewer_id == user.id,
                   and_(Dispute.reviewer_id.is_(None), Dispute.status == DisputeStatus.open))
    query = select(Dispute).where(mine)
    if status:
        query = query.where(Dispute.status == status)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(Dispute.created_at.desc()).offset((page - 1) * limit).limit(limit)).all()
    return {"data": rows, "page": page, "limit": limit, "total": total}


@router.get("/{dispute_id}", response_model=schemas.ApiResponse[schemas.DisputeDetailOut])
def case_file(dispute_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    dispute = load_dispute(db, dispute_id)
    if not can_see(dispute, user):
        raise AppError(403, "FORBIDDEN", "You are not part of this case.")
    return {"data": dispute}


@router.patch("/{dispute_id}/statement", response_model=schemas.ApiResponse[schemas.DisputeOut])
def statement(dispute_id: UUID, body: schemas.StatementIn, user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    dispute = lock_case(db, dispute_id)
    if user.id not in (dispute.client_id, dispute.freelancer_id):
        raise AppError(403, "FORBIDDEN", "Only the two parties can add a statement.")
    if dispute.status != DisputeStatus.open:
        raise AppError(409, "INVALID_STATE", "Statements are closed once the review has started.")
    if user.id == dispute.client_id:
        dispute.client_statement = body.statement
    else:
        dispute.freelancer_statement = body.statement
    db.commit()
    return {"data": dispute}


@router.patch("/{dispute_id}/start-review", response_model=schemas.ApiResponse[schemas.DisputeOut])
def start_review(dispute_id: UUID, user: User = Depends(reviewer_only), db: Session = Depends(get_db)):
    dispute = lock_case(db, dispute_id)
    if dispute.reviewer_id not in (None, user.id):
        raise AppError(409, "ALREADY_ASSIGNED", "Another Reviewer holds this case.")
    if dispute.status != DisputeStatus.open:
        raise AppError(409, "INVALID_STATE", "This case is not open.")
    dispute.reviewer_id = user.id  # takes an unassigned case, or confirms the assigned one
    dispute.status = DisputeStatus.under_review
    db.commit()
    return {"data": dispute}


@router.post("/{dispute_id}/verdict", response_model=schemas.ApiResponse[schemas.DisputeOut])
def verdict(dispute_id: UUID, body: schemas.VerdictIn, user: User = Depends(reviewer_only),
            db: Session = Depends(get_db)):
    if body.decision == Decision.pending:
        raise AppError(422, "VALIDATION_ERROR", "Choose release_to_freelancer, refund_to_client or split_50_50.")
    dispute = lock_case(db, dispute_id)
    if dispute.reviewer_id != user.id:
        raise AppError(403, "FORBIDDEN", "Only the assigned Reviewer can give the verdict.")
    if dispute.status != DisputeStatus.under_review:
        raise AppError(409, "INVALID_STATE", "The case must be under review (and not already resolved).")

    milestone = lock_rows(db, Milestone, dispute.milestone_id)[dispute.milestone_id]
    if body.decision != Decision.refund_to_client and not milestone.submission_url:
        raise AppError(409, "NO_SUBMISSION", "No work was submitted, so only a refund is possible.")
    project = db.get(Project, dispute.project_id)
    people = lock_rows(db, User, dispute.client_id, dispute.freelancer_id)
    execute_verdict(db, dispute, body.decision, body.reviewer_verdict_notes, project, milestone,
                    people[dispute.client_id], people[dispute.freelancer_id])
    db.commit()
    return {"data": dispute}
