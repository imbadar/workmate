"""Opening disputes and choosing a Reviewer."""
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import (Decision, Dispute, DisputeStatus, Milestone, MilestoneStatus, Project, ProjectStatus, Role,
                      TriggerReason, User)
from .wallet import CENT, finish_project_if_done, record_delivery, refund, release

NO_RESPONSE_DAYS = 7


def pick_reviewer(db: Session, project: Project) -> User | None:
    """A Reviewer who shares at least one skill with the project and has the fewest open cases."""
    needed = {s.lower() for s in project.required_skills}
    reviewers = [r for r in db.scalars(select(User).where(User.role == Role.reviewer))
                 if needed & {s.lower() for s in r.skills}]
    if not reviewers:
        return None
    rows = db.execute(select(Dispute.reviewer_id, func.count()).where(
        Dispute.reviewer_id.in_([r.id for r in reviewers]), Dispute.status != DisputeStatus.resolved)
        .group_by(Dispute.reviewer_id)).all()
    load = dict(rows)
    return min(reviewers, key=lambda r: (load.get(r.id, 0), r.created_at))


def open_dispute(db: Session, project: Project, milestone: Milestone, trigger: TriggerReason,
                 client_statement: str, freelancer_statement: str = "") -> Dispute:
    reviewer = pick_reviewer(db, project)
    dispute = Dispute(milestone_id=milestone.id, project_id=project.id, client_id=project.client_id,
                      freelancer_id=project.hired_freelancer_id, reviewer_id=reviewer.id if reviewer else None,
                      trigger_reason=trigger, client_statement=client_statement,
                      freelancer_statement=freelancer_statement)
    milestone.status = MilestoneStatus.disputed
    db.add(dispute)
    db.flush()
    return dispute


def escalation_reason(milestone: Milestone, is_client: bool) -> TriggerReason | None:
    """Which escalation rule applies to this person and step right now (None = not allowed)."""
    now = datetime.now(timezone.utc)
    working = milestone.status in (MilestoneStatus.funded_active, MilestoneStatus.revision_requested)
    if is_client:
        return TriggerReason.deadline_missed if working and milestone.due_date <= now else None
    if milestone.status == MilestoneStatus.revision_requested:
        return TriggerReason.manual_escalation
    waited = milestone.submitted_at and now - milestone.submitted_at >= timedelta(days=NO_RESPONSE_DAYS)
    if milestone.status == MilestoneStatus.submitted and waited:
        return TriggerReason.manual_escalation
    return None


# ---------- Verdict ----------
REFUND_PENALTY = Decimal(10)  # on-time-rate points lost by a Freelancer whose step is refunded


def execute_verdict(db: Session, dispute: Dispute, decision: Decision, notes: str,
                    project: Project, milestone: Milestone, client: User, freelancer: User) -> None:
    """Apply the Reviewer's decision: move the money, settle the step and close the case.
    The caller holds the row locks and commits, so all of it happens or none of it does."""
    amount = milestone.amount
    on_time = milestone.submitted_at is not None and milestone.submitted_at <= milestone.due_date

    if decision == Decision.release_to_freelancer:
        release(db, project, milestone, client, freelancer, amount)
        record_delivery(freelancer, on_time)
        milestone.status = MilestoneStatus.approved
    elif decision == Decision.split_50_50:
        freelancer_half = (amount / 2).quantize(CENT, ROUND_HALF_UP)
        refund(db, project, milestone, client, amount - freelancer_half)
        release(db, project, milestone, client, freelancer, freelancer_half)  # fee only on the paid half
        record_delivery(freelancer, on_time)
        milestone.status = MilestoneStatus.approved
    else:  # refund_to_client
        refund(db, project, milestone, client, amount)
        freelancer.on_time_rate = max(Decimal(0), Decimal(freelancer.on_time_rate) - REFUND_PENALTY)
        milestone.status = MilestoneStatus.refunded
        project.status = ProjectStatus.cancelled  # later steps stay locked

    if milestone.status == MilestoneStatus.approved:
        milestone.approved_at = datetime.now(timezone.utc)
        finish_project_if_done(project)
    dispute.decision = decision
    dispute.reviewer_verdict_notes = notes
    dispute.status = DisputeStatus.resolved
    dispute.resolved_at = datetime.now(timezone.utc)
