"""/api/dashboard: one summary per role. More figures are added in later steps."""
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..core.deps import require_roles
from ..database import get_db
from ..models import Dispute, DisputeStatus, Project, Proposal, Role, User

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def count(db: Session, model, *filters) -> int:
    return db.scalar(select(func.count()).select_from(model).where(*filters))


@router.get("/client")
def client_dashboard(user: User = Depends(require_roles(Role.client)), db: Session = Depends(get_db)):
    return {"success": True, "data": {
        "projects": count(db, Project, Project.client_id == user.id),
        "walletBalance": float(user.wallet_balance), "lockedBalance": float(user.locked_balance)}}


@router.get("/freelancer")
def freelancer_dashboard(user: User = Depends(require_roles(Role.freelancer)), db: Session = Depends(get_db)):
    return {"success": True, "data": {
        "proposals": count(db, Proposal, Proposal.freelancer_id == user.id),
        "walletBalance": float(user.wallet_balance), "completedCount": user.completed_count,
        "onTimeRate": float(user.on_time_rate)}}


@router.get("/reviewer")
def reviewer_dashboard(user: User = Depends(require_roles(Role.reviewer)), db: Session = Depends(get_db)):
    unresolved = Dispute.status != DisputeStatus.resolved
    return {"success": True, "data": {
        "assigned": count(db, Dispute, Dispute.reviewer_id == user.id, unresolved),
        "unassigned": count(db, Dispute, Dispute.reviewer_id.is_(None), unresolved)}}
