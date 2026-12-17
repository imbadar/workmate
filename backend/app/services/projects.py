"""Business rules for publishing and viewing projects."""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.errors import AppError
from ..models import Dispute, Project, User
from ..schemas import MilestoneIn


def as_utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def check_steps(steps: list[MilestoneIn], total_budget) -> None:
    if [s.step_order for s in steps] != list(range(1, len(steps) + 1)):
        raise AppError(422, "VALIDATION_ERROR", "Steps must be numbered 1, 2, 3 in order.")
    previous = datetime.now(timezone.utc)
    for step in steps:
        if as_utc(step.due_date) <= previous:
            raise AppError(422, "VALIDATION_ERROR", "Due dates must be in the future and in increasing order.")
        previous = as_utc(step.due_date)
    if sum(s.amount for s in steps) != total_budget:
        raise AppError(422, "BUDGET_MISMATCH", "Step amounts must add up to the total budget.")


def get_project(db: Session, project_id) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise AppError(404, "NOT_FOUND", "Project not found.")
    return project


def is_participant(db: Session, project: Project, user: User) -> bool:
    """The owner, the hired Freelancer, or a Reviewer assigned to one of its disputes."""
    if user.id in (project.client_id, project.hired_freelancer_id):
        return True
    query = select(Dispute.id).where(Dispute.project_id == project.id, Dispute.reviewer_id == user.id).limit(1)
    return db.scalar(query) is not None
