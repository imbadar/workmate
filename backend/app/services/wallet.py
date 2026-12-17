"""Wallet and fee engine. Every balance change has a matching ledger row, and all of it
happens inside the caller's database transaction, so it either fully happens or not at all."""
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Milestone, MilestoneStatus, Project, ProjectStatus, Transaction, TransactionType, User

FEE_RATE = Decimal("0.08")
CENT = Decimal("0.01")


def lock_rows(db: Session, model, *ids):
    """SELECT ... FOR UPDATE: other requests wait here until this transaction ends.
    Rows are locked in id order, so two requests can never wait for each other (no deadlock)."""
    rows = db.scalars(select(model).where(model.id.in_(ids)).order_by(model.id).with_for_update()
                      .execution_options(populate_existing=True)).all()
    return {row.id: row for row in rows}


def add_entry(db: Session, project: Project, milestone: Milestone | None, kind: TransactionType,
              from_user: User | None, to_user: User | None, gross: Decimal, fee: Decimal, net: Decimal) -> None:
    """Ledger rows are only ever inserted, never changed."""
    db.add(Transaction(project_id=project.id, milestone_id=milestone.id if milestone else None,
                       from_user_id=from_user.id if from_user else None, to_user_id=to_user.id if to_user else None,
                       type=kind, gross_amount=gross, platform_fee=fee, net_amount=net))


def release(db: Session, project: Project, milestone: Milestone, client: User, freelancer: User,
            amount: Decimal) -> Decimal:
    """Pay `amount` of locked money to the Freelancer minus the 8% platform fee."""
    fee = (amount * FEE_RATE).quantize(CENT, ROUND_HALF_UP)
    net = amount - fee
    client.locked_balance -= amount
    freelancer.wallet_balance += net
    add_entry(db, project, milestone, TransactionType.step_release, client, freelancer, amount, fee, net)
    add_entry(db, project, milestone, TransactionType.platform_fee, client, None, fee, Decimal(0), fee)
    return net


def refund(db: Session, project: Project, milestone: Milestone, client: User, amount: Decimal) -> None:
    """Return `amount` of locked money to the Client's wallet. No fee."""
    client.locked_balance -= amount
    client.wallet_balance += amount
    add_entry(db, project, milestone, TransactionType.dispute_refund, None, client, amount, Decimal(0), amount)


def record_delivery(freelancer: User, on_time: bool) -> None:
    """onTimeRate is the average over completed steps (100 for on time, 0 for late)."""
    done = freelancer.completed_count
    rate = (Decimal(freelancer.on_time_rate) * done + (100 if on_time else 0)) / (done + 1)
    freelancer.on_time_rate = rate.quantize(CENT, ROUND_HALF_UP)
    freelancer.completed_count = done + 1


def finish_project_if_done(project: Project) -> None:
    if all(m.status == MilestoneStatus.approved for m in project.milestones):
        project.status = ProjectStatus.completed
