"""Wallet: simulated deposits, balances and the ledger."""
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .. import schemas
from ..core.deps import require_roles
from ..core.errors import AppError
from ..database import get_db
from ..models import Milestone, MilestoneStatus, Project, ProjectStatus, Role, Transaction, TransactionType, User
from ..services.wallet import add_entry, lock_rows

project_router = APIRouter(prefix="/api/projects", tags=["wallet"])
router = APIRouter(prefix="/api/wallet", tags=["wallet"])
MAX_WALLET = Decimal("9999999.99")
PENDING = (MilestoneStatus.funded_active, MilestoneStatus.submitted, MilestoneStatus.revision_requested,
           MilestoneStatus.disputed)


@project_router.post("/{project_id}/deposit", response_model=schemas.ApiResponse[schemas.WalletOut])
def deposit(project_id: UUID, body: schemas.DepositIn, user: User = Depends(require_roles(Role.client)),
            db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise AppError(404, "NOT_FOUND", "Project not found.")
    if project.client_id != user.id:
        raise AppError(403, "FORBIDDEN", "Only the project owner can deposit here.")
    if project.status in (ProjectStatus.completed, ProjectStatus.cancelled):
        raise AppError(409, "PROJECT_CLOSED", "This project is closed.")
    client = lock_rows(db, User, user.id)[user.id]
    if client.wallet_balance + body.amount > MAX_WALLET:
        raise AppError(422, "VALIDATION_ERROR", "That deposit would make the wallet too large.")
    client.wallet_balance += body.amount
    add_entry(db, project, None, TransactionType.deposit, None, client, body.amount, Decimal(0), body.amount)
    db.commit()
    return {"data": {"wallet_balance": client.wallet_balance, "locked_balance": client.locked_balance}}


@router.get("", response_model=schemas.ApiResponse[schemas.WalletOut])
def balances(user: User = Depends(require_roles(Role.client, Role.freelancer)), db: Session = Depends(get_db)):
    pending = Decimal(0)
    if user.role == Role.freelancer:  # money waiting for this Freelancer, not yet spendable
        pending = db.scalar(select(func.coalesce(func.sum(Milestone.amount), 0)).join(Project).where(
            Project.hired_freelancer_id == user.id, Milestone.status.in_(PENDING)))
    return {"data": {"wallet_balance": user.wallet_balance, "locked_balance": user.locked_balance,
                     "pending_amount": pending}}


@router.get("/transactions", response_model=schemas.Page[schemas.TransactionOut])
def ledger(page: int = Query(1, ge=1), limit: int = Query(10, ge=1, le=50),
           user: User = Depends(require_roles(Role.client, Role.freelancer)), db: Session = Depends(get_db)):
    query = select(Transaction).where(or_(Transaction.from_user_id == user.id, Transaction.to_user_id == user.id))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(Transaction.created_at.desc(), Transaction.id).offset((page - 1) * limit)
                      .limit(limit)).all()
    return {"data": rows, "page": page, "limit": limit, "total": total}
