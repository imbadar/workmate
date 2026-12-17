"""/api/milestones: the step workflow (fund, submit, approve, reject, escalate)."""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import schemas
from ..core.deps import get_current_user, require_roles
from ..core.errors import AppError
from ..database import get_db
from ..models import (Dispute, Milestone, MilestoneStatus, Project, ProjectStatus, Role, TransactionType,
                      TriggerReason, User)
from ..services.disputes import escalation_reason, open_dispute
from ..services.projects import as_utc, is_participant
from ..services.wallet import add_entry, finish_project_if_done, lock_rows, record_delivery, release

router = APIRouter(prefix="/api/milestones", tags=["milestones"])
client_only = require_roles(Role.client)
freelancer_only = require_roles(Role.freelancer)


def locked_step(db: Session, milestone_id: UUID) -> tuple[Project, Milestone]:
    """Load a step and lock its project, then the step. Locking the project first for every
    change means two requests on the same project are handled one after the other."""
    found = db.get(Milestone, milestone_id)
    if not found:
        raise AppError(404, "NOT_FOUND", "Step not found.")
    project = lock_rows(db, Project, found.project_id)[found.project_id]
    milestone = lock_rows(db, Milestone, milestone_id)[milestone_id]
    return project, milestone


def need_state(ok: bool, message: str = "This step is not in the right state for that action.") -> None:
    if not ok:
        raise AppError(409, "INVALID_STATE", message)


@router.get("/{milestone_id}", response_model=schemas.ApiResponse[schemas.MilestoneOut])
def details(milestone_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    milestone = db.get(Milestone, milestone_id)
    if not milestone:
        raise AppError(404, "NOT_FOUND", "Step not found.")
    if not is_participant(db, milestone.project, user):
        raise AppError(403, "FORBIDDEN", "You are not part of this project.")
    return {"data": milestone}


@router.post("/{milestone_id}/fund", response_model=schemas.ApiResponse[schemas.MilestoneOut])
def fund(milestone_id: UUID, body: schemas.FundIn, user: User = Depends(client_only), db: Session = Depends(get_db)):
    project, milestone = locked_step(db, milestone_id)
    if project.client_id != user.id:
        raise AppError(403, "FORBIDDEN", "Only the project owner can lock payment.")
    need_state(project.status == ProjectStatus.in_progress and milestone.status == MilestoneStatus.locked,
               "Only a locked step of a project in progress can be funded.")
    earlier = db.scalars(select(Milestone.status).where(Milestone.project_id == project.id,
                                                        Milestone.step_order < milestone.step_order)).all()
    if any(status != MilestoneStatus.approved for status in earlier):
        raise AppError(409, "PREVIOUS_STEP_OPEN", "Every earlier step must be approved first.")

    now = datetime.now(timezone.utc)
    if body.due_date is not None:
        if as_utc(body.due_date) <= now:
            raise AppError(422, "VALIDATION_ERROR", "The due date must be in the future.")
        milestone.due_date = as_utc(body.due_date)
    elif milestone.due_date <= now:
        raise AppError(422, "VALIDATION_ERROR", "The due date has passed. Send a new dueDate.")

    client = lock_rows(db, User, user.id)[user.id]
    if client.wallet_balance < milestone.amount:
        raise AppError(409, "INSUFFICIENT_FUNDS", "Your wallet balance is lower than this step's amount.")
    client.wallet_balance -= milestone.amount
    client.locked_balance += milestone.amount
    add_entry(db, project, milestone, TransactionType.step_lock, client, None,
              milestone.amount, 0, milestone.amount)
    milestone.status = MilestoneStatus.funded_active
    db.commit()
    return {"data": milestone}


@router.post("/{milestone_id}/submit", response_model=schemas.ApiResponse[schemas.MilestoneOut])
def submit(milestone_id: UUID, body: schemas.SubmitIn, user: User = Depends(freelancer_only),
           db: Session = Depends(get_db)):
    project, milestone = locked_step(db, milestone_id)
    if project.hired_freelancer_id != user.id:
        raise AppError(403, "FORBIDDEN", "Only the hired Freelancer can submit work.")
    need_state(milestone.status in (MilestoneStatus.funded_active, MilestoneStatus.revision_requested))
    milestone.submission_url = str(body.submission_url)
    milestone.submission_notes = body.submission_notes
    milestone.submitted_at = datetime.now(timezone.utc)
    milestone.status = MilestoneStatus.submitted
    db.commit()
    return {"data": milestone}


@router.post("/{milestone_id}/approve", response_model=schemas.ApiResponse[schemas.MilestoneOut])
def approve(milestone_id: UUID, user: User = Depends(client_only), db: Session = Depends(get_db)):
    project, milestone = locked_step(db, milestone_id)
    if project.client_id != user.id:
        raise AppError(403, "FORBIDDEN", "Only the project owner can approve.")
    need_state(milestone.status == MilestoneStatus.submitted, "Only a submitted step can be approved.")

    people = lock_rows(db, User, project.client_id, project.hired_freelancer_id)
    client, freelancer = people[project.client_id], people[project.hired_freelancer_id]
    release(db, project, milestone, client, freelancer, milestone.amount)
    record_delivery(freelancer, on_time=milestone.submitted_at <= milestone.due_date)
    milestone.status = MilestoneStatus.approved
    milestone.approved_at = datetime.now(timezone.utc)
    finish_project_if_done(project)
    db.commit()
    return {"data": milestone}


@router.post("/{milestone_id}/reject", response_model=schemas.ApiResponse[schemas.MilestoneOut])
def reject(milestone_id: UUID, body: schemas.RejectIn, user: User = Depends(client_only),
           db: Session = Depends(get_db)):
    project, milestone = locked_step(db, milestone_id)
    if project.client_id != user.id:
        raise AppError(403, "FORBIDDEN", "Only the project owner can reject.")
    need_state(milestone.status == MilestoneStatus.submitted, "Only a submitted step can be rejected.")

    milestone.rejection_count += 1
    milestone.revision_feedback = body.reason
    if milestone.rejection_count < 2:
        milestone.status = MilestoneStatus.revision_requested
    else:  # second strike: automatic dispute
        open_dispute(db, project, milestone, TriggerReason.max_rejections_reached, body.reason)
    db.commit()
    return {"data": milestone}


@router.post("/{milestone_id}/escalate", status_code=201, response_model=schemas.ApiResponse[schemas.DisputeOut])
def escalate(milestone_id: UUID, body: schemas.EscalateIn, user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    project, milestone = locked_step(db, milestone_id)
    if user.id not in (project.client_id, project.hired_freelancer_id):
        raise AppError(403, "FORBIDDEN", "Only the Client or the hired Freelancer can escalate.")
    if db.scalar(select(Dispute.id).where(Dispute.milestone_id == milestone.id)):
        raise AppError(409, "DISPUTE_EXISTS", "This step already has a dispute.")
    is_client = user.id == project.client_id
    reason = escalation_reason(milestone, is_client) if project.status == ProjectStatus.in_progress else None
    if reason is None:
        raise AppError(409, "NOT_ELIGIBLE", "This step cannot be escalated right now.")

    dispute = open_dispute(db, project, milestone, reason,
                           client_statement=body.statement if is_client else "Awaiting client statement.",
                           freelancer_statement="" if is_client else body.statement)
    db.commit()
    return {"data": dispute}
