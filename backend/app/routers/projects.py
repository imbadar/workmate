"""/api/projects: AI planner, publishing, browsing and cancelling."""
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import schemas
from ..core.deps import get_current_user, require_roles
from ..core.errors import AppError
from ..core.rate_limit import ai_limiter
from ..database import get_db
from ..models import Milestone, Project, ProjectStatus, ProposalStatus, Role, User
from ..services.planner import make_plan
from ..services.projects import as_utc, check_steps, get_project, is_participant
from ..services.users import clean_skills

router = APIRouter(prefix="/api/projects", tags=["projects"])
client_only = require_roles(Role.client)


def paginate(db: Session, query, page: int, limit: int) -> dict:
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(Project.created_at.desc()).offset((page - 1) * limit).limit(limit)).all()
    return {"data": rows, "page": page, "limit": limit, "total": total}


@router.post("/ai-plan", response_model=schemas.ApiResponse[schemas.AiPlanOut])
def ai_plan(body: schemas.AiPlanIn, user: User = Depends(client_only)):
    if not ai_limiter.allow(str(user.id)):
        raise AppError(429, "RATE_LIMITED", "AI limit reached. Try again later.")
    return {"data": make_plan(body.title, body.raw_description, body.total_budget)}


@router.post("", status_code=201, response_model=schemas.ApiResponse[schemas.ProjectDetailOut])
def publish(body: schemas.ProjectCreate, user: User = Depends(client_only), db: Session = Depends(get_db)):
    check_steps(body.milestones, body.total_budget)
    skills = clean_skills(body.required_skills)
    if not skills:
        raise AppError(422, "VALIDATION_ERROR", "Add at least one required skill.")
    project = Project(client_id=user.id, title=body.title, raw_description=body.raw_description,
                      ai_summary=body.ai_summary, required_skills=skills, total_budget=body.total_budget)
    project.milestones = [Milestone(**{**step.model_dump(), "due_date": as_utc(step.due_date)})
                          for step in body.milestones]
    db.add(project)
    db.commit()  # project and steps are saved together, or not at all
    db.refresh(project)
    return {"data": project}


@router.get("", response_model=schemas.Page[schemas.ProjectOut])
def browse(skill: str | None = None, min_budget: Decimal | None = Query(None, alias="minBudget"),
           max_budget: Decimal | None = Query(None, alias="maxBudget"), page: int = Query(1, ge=1),
           limit: int = Query(10, ge=1, le=50), _: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    query = select(Project).where(Project.status == ProjectStatus.open)
    if skill:
        joined = func.concat("|", func.lower(func.array_to_string(Project.required_skills, "|")), "|")
        query = query.where(joined.contains(f"|{skill.strip().lower()}|", autoescape=True))
    if min_budget is not None:
        query = query.where(Project.total_budget >= min_budget)
    if max_budget is not None:
        query = query.where(Project.total_budget <= max_budget)
    return paginate(db, query, page, limit)


# Must stay above /{project_id}, otherwise "mine" would be read as an id
@router.get("/mine", response_model=schemas.Page[schemas.ProjectOut])
def mine(page: int = Query(1, ge=1), limit: int = Query(10, ge=1, le=50),
         user: User = Depends(require_roles(Role.client, Role.freelancer)), db: Session = Depends(get_db)):
    owner = Project.client_id if user.role == Role.client else Project.hired_freelancer_id
    return paginate(db, select(Project).where(owner == user.id), page, limit)


@router.get("/{project_id}", response_model=schemas.ApiResponse[schemas.ProjectDetailOut])
def details(project_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = get_project(db, project_id)
    if project.status != ProjectStatus.open and not is_participant(db, project, user):
        raise AppError(403, "FORBIDDEN", "You are not part of this project.")
    return {"data": project}


@router.get("/{project_id}/milestones", response_model=schemas.ApiResponse[list[schemas.MilestoneOut]])
def steps(project_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = get_project(db, project_id)
    if not is_participant(db, project, user):
        raise AppError(403, "FORBIDDEN", "You are not part of this project.")
    return {"data": project.milestones}


@router.patch("/{project_id}/cancel", response_model=schemas.ApiResponse[schemas.ProjectOut])
def cancel(project_id: UUID, user: User = Depends(client_only), db: Session = Depends(get_db)):
    # Lock the row so that hiring and cancelling cannot happen at the same moment
    project = db.scalar(select(Project).where(Project.id == project_id).with_for_update())
    if not project:
        raise AppError(404, "NOT_FOUND", "Project not found.")
    if project.client_id != user.id:
        raise AppError(403, "FORBIDDEN", "Only the owner can cancel this project.")
    if project.status != ProjectStatus.open:
        raise AppError(409, "INVALID_STATE", "Only an open project can be cancelled.")
    project.status = ProjectStatus.cancelled
    for proposal in project.proposals:
        if proposal.status in (ProposalStatus.pending, ProposalStatus.shortlisted):
            proposal.status = ProposalStatus.rejected
    db.commit()
    db.refresh(project)
    return {"data": project}
