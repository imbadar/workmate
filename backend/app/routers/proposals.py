"""Proposals: applying (under /api/projects) and managing them (under /api/proposals)."""
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import schemas
from ..core.deps import require_roles
from ..core.errors import AppError
from ..core.rate_limit import ai_limiter
from ..database import get_db
from ..models import Project, ProjectStatus, Proposal, ProposalStatus, Role, User
from ..services.matching import match_score, rescale
from ..services.pitch import make_pitch
from ..services.projects import get_project

project_router = APIRouter(prefix="/api/projects", tags=["proposals"])
router = APIRouter(prefix="/api/proposals", tags=["proposals"])
client_only = require_roles(Role.client)
freelancer_only = require_roles(Role.freelancer)
OPEN_STATES = (ProposalStatus.pending, ProposalStatus.shortlisted)


def check_bid_fits_steps(project: Project, bid: Decimal) -> None:
    """Every step must still be worth at least 1 after the budget is scaled to this bid."""
    if min(rescale([m.amount for m in project.milestones], bid)) < 1:
        raise AppError(422, "VALIDATION_ERROR", "This bid is too low for the project's steps.")


def owned_proposal(db: Session, proposal_id: UUID, user: User) -> Proposal:
    proposal = db.get(Proposal, proposal_id)
    if not proposal:
        raise AppError(404, "NOT_FOUND", "Proposal not found.")
    if proposal.project.client_id != user.id:
        raise AppError(403, "FORBIDDEN", "Only the project owner can do this.")
    return proposal


# ---------- Under /api/projects ----------
@project_router.post("/{project_id}/proposals/draft-pitch", response_model=schemas.ApiResponse[schemas.PitchOut])
def draft_pitch(project_id: UUID, user: User = Depends(freelancer_only), db: Session = Depends(get_db)):
    project = get_project(db, project_id)
    if project.status != ProjectStatus.open:
        raise AppError(409, "PROJECT_NOT_OPEN", "This project is no longer open.")
    if not ai_limiter.allow(str(user.id)):
        raise AppError(429, "RATE_LIMITED", "AI limit reached. Try again later.")
    return {"data": make_pitch(project, user)}


@project_router.post("/{project_id}/proposals", status_code=201,
                     response_model=schemas.ApiResponse[schemas.ProposalOut])
def apply(project_id: UUID, body: schemas.ProposalCreate, user: User = Depends(freelancer_only),
          db: Session = Depends(get_db)):
    # A shared lock stops the Client hiring someone else while this proposal is being saved
    project = db.scalar(select(Project).where(Project.id == project_id).with_for_update(read=True))
    if not project:
        raise AppError(404, "NOT_FOUND", "Project not found.")
    if project.status != ProjectStatus.open:
        raise AppError(409, "PROJECT_NOT_OPEN", "This project is no longer open.")
    if db.scalar(select(Proposal.id).where(Proposal.project_id == project.id, Proposal.freelancer_id == user.id)):
        raise AppError(409, "ALREADY_APPLIED", "You already applied to this project.")
    check_bid_fits_steps(project, body.bid_amount)

    score = match_score(project.required_skills, user.skills, user.on_time_rate, body.bid_amount,
                        project.total_budget)
    proposal = Proposal(project_id=project.id, freelancer_id=user.id, cover_letter=body.cover_letter,
                        bid_amount=body.bid_amount, estimated_days=body.estimated_days, ai_match_score=score)
    db.add(proposal)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "ALREADY_APPLIED", "You already applied to this project.")
    db.refresh(proposal)
    return {"data": proposal}


@project_router.get("/{project_id}/proposals", response_model=schemas.ApiResponse[list[schemas.ProposalOut]])
def ranked(project_id: UUID, user: User = Depends(client_only), db: Session = Depends(get_db)):
    project = get_project(db, project_id)
    if project.client_id != user.id:
        raise AppError(403, "FORBIDDEN", "Only the project owner can see the proposals.")
    rows = db.scalars(select(Proposal).where(Proposal.project_id == project.id)
                      .order_by(Proposal.ai_match_score.desc(), Proposal.created_at)).all()
    return {"data": rows}


# ---------- Under /api/proposals ----------
@router.get("/mine", response_model=schemas.Page[schemas.ProposalWithProject])
def mine(page: int = Query(1, ge=1), limit: int = Query(10, ge=1, le=50),
         user: User = Depends(freelancer_only), db: Session = Depends(get_db)):
    query = select(Proposal).where(Proposal.freelancer_id == user.id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(Proposal.created_at.desc()).offset((page - 1) * limit).limit(limit)).all()
    return {"data": rows, "page": page, "limit": limit, "total": total}


@router.patch("/{proposal_id}/shortlist", response_model=schemas.ApiResponse[schemas.ProposalOut])
def shortlist(proposal_id: UUID, user: User = Depends(client_only), db: Session = Depends(get_db)):
    proposal = owned_proposal(db, proposal_id, user)
    if proposal.status not in OPEN_STATES:
        raise AppError(409, "PROPOSAL_NOT_AVAILABLE", "This proposal is no longer available.")
    proposal.status = ProposalStatus.shortlisted
    db.commit()
    db.refresh(proposal)
    return {"data": proposal}


@router.post("/{proposal_id}/accept", response_model=schemas.ApiResponse[schemas.ProjectDetailOut])
def accept(proposal_id: UUID, user: User = Depends(client_only), db: Session = Depends(get_db)):
    """Hire: one transaction that changes the proposals, the project and every step amount."""
    proposal = owned_proposal(db, proposal_id, user)
    project = db.scalar(select(Project).where(Project.id == proposal.project_id).with_for_update())
    db.refresh(proposal)
    if project.status != ProjectStatus.open:
        raise AppError(409, "PROJECT_NOT_OPEN", "This project is no longer open.")
    if proposal.status not in OPEN_STATES:
        raise AppError(409, "PROPOSAL_NOT_AVAILABLE", "This proposal is no longer available.")
    check_bid_fits_steps(project, proposal.bid_amount)

    for other in project.proposals:
        if other.id == proposal.id:
            other.status = ProposalStatus.accepted
        elif other.status in OPEN_STATES:
            other.status = ProposalStatus.rejected
    for step, amount in zip(project.milestones, rescale([m.amount for m in project.milestones], proposal.bid_amount)):
        step.amount = amount
    project.total_budget = proposal.bid_amount
    project.hired_freelancer_id = proposal.freelancer_id
    project.status = ProjectStatus.in_progress
    db.commit()
    db.refresh(project)
    return {"data": project}
