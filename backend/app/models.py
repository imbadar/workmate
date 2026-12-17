"""SQLAlchemy models: the 6 tables from the Assignment 3 design."""
import enum
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (CheckConstraint, DateTime, Enum, ForeignKey, Index, Numeric, String,
                        Text, UniqueConstraint, func, text)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


# ---------- Enums ----------
class Role(str, enum.Enum):
    client = "client"
    freelancer = "freelancer"
    reviewer = "reviewer"


class ProjectStatus(str, enum.Enum):
    open = "open"
    in_progress = "in_progress"
    completed = "completed"
    cancelled = "cancelled"


class ProposalStatus(str, enum.Enum):
    pending = "pending"
    shortlisted = "shortlisted"
    accepted = "accepted"
    rejected = "rejected"


class MilestoneStatus(str, enum.Enum):
    locked = "locked"
    funded_active = "funded_active"
    submitted = "submitted"
    revision_requested = "revision_requested"
    approved = "approved"
    disputed = "disputed"
    refunded = "refunded"


class TriggerReason(str, enum.Enum):
    max_rejections_reached = "max_rejections_reached"
    deadline_missed = "deadline_missed"
    manual_escalation = "manual_escalation"


class DisputeStatus(str, enum.Enum):
    open = "open"
    under_review = "under_review"
    resolved = "resolved"


class Decision(str, enum.Enum):
    pending = "pending"
    release_to_freelancer = "release_to_freelancer"
    refund_to_client = "refund_to_client"
    split_50_50 = "split_50_50"


class TransactionType(str, enum.Enum):
    deposit = "deposit"
    step_lock = "step_lock"
    step_release = "step_release"
    platform_fee = "platform_fee"
    dispute_refund = "dispute_refund"


# ---------- Column helpers ----------
def pk():
    return mapped_column(primary_key=True, default=uuid.uuid4)


def fk(target: str, **kwargs):
    return mapped_column(ForeignKey(target), **kwargs)


def money(**kwargs):
    return mapped_column(Numeric(12, 2), **kwargs)


def created():
    return mapped_column(DateTime(timezone=True), server_default=func.now())


def updated():
    return mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


# ---------- Tables ----------
class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("hourly_rate >= 0", name="ck_users_hourly_rate"),
        CheckConstraint("wallet_balance >= 0", name="ck_users_wallet"),
        CheckConstraint("locked_balance >= 0", name="ck_users_locked"),
        CheckConstraint("on_time_rate BETWEEN 0 AND 100", name="ck_users_on_time"),
        CheckConstraint("completed_count >= 0", name="ck_users_completed"),
    )

    id: Mapped[uuid.UUID] = pk()
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    # deferred: not loaded by normal queries (like select:false in Mongoose)
    password_hash: Mapped[str] = mapped_column(String(255), deferred=True)
    role: Mapped[Role] = mapped_column(Enum(Role, name="user_role"))
    skills: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, server_default=text("'{}'"))
    hourly_rate: Mapped[Decimal] = money(default=0, server_default="0")
    wallet_balance: Mapped[Decimal] = money(default=0, server_default="0")
    locked_balance: Mapped[Decimal] = money(default=0, server_default="0")
    on_time_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=100, server_default="100")
    completed_count: Mapped[int] = mapped_column(default=0, server_default="0")
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint("char_length(title) >= 5", name="ck_projects_title"),
        CheckConstraint("total_budget >= 10", name="ck_projects_budget"),
    )

    id: Mapped[uuid.UUID] = pk()
    client_id: Mapped[uuid.UUID] = fk("users.id", index=True)
    hired_freelancer_id: Mapped[uuid.UUID | None] = fk("users.id")
    title: Mapped[str] = mapped_column(String(150))
    raw_description: Mapped[str] = mapped_column(Text)
    ai_summary: Mapped[str] = mapped_column(Text, default="", server_default="")
    required_skills: Mapped[list[str]] = mapped_column(ARRAY(String))
    total_budget: Mapped[Decimal] = money()
    status: Mapped[ProjectStatus] = mapped_column(
        Enum(ProjectStatus, name="project_status"), default=ProjectStatus.open, index=True)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()

    client: Mapped[User] = relationship(foreign_keys=[client_id])
    hired_freelancer: Mapped[User | None] = relationship(foreign_keys=[hired_freelancer_id])
    milestones: Mapped[list["Milestone"]] = relationship(
        back_populates="project", order_by="Milestone.step_order", cascade="all, delete-orphan")
    proposals: Mapped[list["Proposal"]] = relationship(back_populates="project")


class Proposal(Base):
    __tablename__ = "proposals"
    __table_args__ = (
        UniqueConstraint("project_id", "freelancer_id", name="uq_proposal_per_freelancer"),
        CheckConstraint("bid_amount >= 10", name="ck_proposals_bid"),
        CheckConstraint("estimated_days >= 1", name="ck_proposals_days"),
        CheckConstraint("ai_match_score BETWEEN 0 AND 100", name="ck_proposals_score"),
    )

    id: Mapped[uuid.UUID] = pk()
    project_id: Mapped[uuid.UUID] = fk("projects.id", index=True)
    freelancer_id: Mapped[uuid.UUID] = fk("users.id", index=True)
    cover_letter: Mapped[str] = mapped_column(Text)
    bid_amount: Mapped[Decimal] = money()
    estimated_days: Mapped[int]
    ai_match_score: Mapped[int]
    status: Mapped[ProposalStatus] = mapped_column(
        Enum(ProposalStatus, name="proposal_status"), default=ProposalStatus.pending)
    created_at: Mapped[datetime] = created()

    project: Mapped[Project] = relationship(back_populates="proposals")
    freelancer: Mapped[User] = relationship()


class Milestone(Base):
    __tablename__ = "milestones"
    __table_args__ = (
        UniqueConstraint("project_id", "step_order", name="uq_milestone_step"),
        CheckConstraint("step_order >= 1", name="ck_milestones_order"),
        CheckConstraint("amount >= 1", name="ck_milestones_amount"),
        CheckConstraint("rejection_count BETWEEN 0 AND 2", name="ck_milestones_rejections"),
    )

    id: Mapped[uuid.UUID] = pk()
    project_id: Mapped[uuid.UUID] = fk("projects.id", index=True)
    step_order: Mapped[int]
    title: Mapped[str] = mapped_column(String(150))
    deliverable_criteria: Mapped[str] = mapped_column(Text)
    amount: Mapped[Decimal] = money()
    due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[MilestoneStatus] = mapped_column(
        Enum(MilestoneStatus, name="milestone_status"), default=MilestoneStatus.locked)
    submission_url: Mapped[str | None] = mapped_column(String(500))
    submission_notes: Mapped[str] = mapped_column(Text, default="", server_default="")
    revision_feedback: Mapped[str] = mapped_column(Text, default="", server_default="")
    rejection_count: Mapped[int] = mapped_column(default=0, server_default="0")
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    project: Mapped[Project] = relationship(back_populates="milestones")
    dispute: Mapped["Dispute | None"] = relationship(back_populates="milestone")


class Dispute(Base):
    __tablename__ = "disputes"
    __table_args__ = (Index("ix_disputes_reviewer_status", "reviewer_id", "status"),)

    id: Mapped[uuid.UUID] = pk()
    milestone_id: Mapped[uuid.UUID] = fk("milestones.id", unique=True)
    project_id: Mapped[uuid.UUID] = fk("projects.id")
    client_id: Mapped[uuid.UUID] = fk("users.id")
    freelancer_id: Mapped[uuid.UUID] = fk("users.id")
    reviewer_id: Mapped[uuid.UUID | None] = fk("users.id")
    trigger_reason: Mapped[TriggerReason] = mapped_column(Enum(TriggerReason, name="dispute_trigger"))
    client_statement: Mapped[str] = mapped_column(Text)
    freelancer_statement: Mapped[str] = mapped_column(Text, default="", server_default="")
    status: Mapped[DisputeStatus] = mapped_column(
        Enum(DisputeStatus, name="dispute_status"), default=DisputeStatus.open)
    decision: Mapped[Decision] = mapped_column(
        Enum(Decision, name="dispute_decision"), default=Decision.pending)
    reviewer_verdict_notes: Mapped[str] = mapped_column(Text, default="", server_default="")
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created()

    milestone: Mapped[Milestone] = relationship(back_populates="dispute")
    project: Mapped[Project] = relationship()
    client: Mapped[User] = relationship(foreign_keys=[client_id])
    freelancer: Mapped[User] = relationship(foreign_keys=[freelancer_id])
    reviewer: Mapped[User | None] = relationship(foreign_keys=[reviewer_id])


class Transaction(Base):
    """Append-only ledger: rows are inserted, never updated or deleted."""
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("gross_amount >= 0", name="ck_tx_gross"),
        CheckConstraint("platform_fee >= 0", name="ck_tx_fee"),
        CheckConstraint("net_amount >= 0", name="ck_tx_net"),
    )

    id: Mapped[uuid.UUID] = pk()
    project_id: Mapped[uuid.UUID] = fk("projects.id", index=True)
    milestone_id: Mapped[uuid.UUID | None] = fk("milestones.id")
    from_user_id: Mapped[uuid.UUID | None] = fk("users.id", index=True)
    to_user_id: Mapped[uuid.UUID | None] = fk("users.id", index=True)
    type: Mapped[TransactionType] = mapped_column(Enum(TransactionType, name="transaction_type"))
    gross_amount: Mapped[Decimal] = money()
    platform_fee: Mapped[Decimal] = money(default=0, server_default="0")
    net_amount: Mapped[Decimal] = money()
    created_at: Mapped[datetime] = created()
