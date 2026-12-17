"""Pydantic schemas: what the API accepts and returns.

JSON uses camelCase (fullName), matching the Assignment 3 design.
Python and PostgreSQL use snake_case (full_name).
"""
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Generic, TypeVar
from uuid import UUID

from pydantic import (BaseModel, ConfigDict, EmailStr, Field, HttpUrl, PlainSerializer,
                      StringConstraints)
from pydantic.alias_generators import to_camel

from .models import (Decision, DisputeStatus, MilestoneStatus, ProjectStatus, ProposalStatus, Role,
                     TransactionType, TriggerReason)


class Schema(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


# Money is exact (Decimal) inside Python and a plain number in JSON
Money = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]
MoneyIn = Annotated[Decimal, Field(max_digits=12, decimal_places=2)]


def text_of(min_length: int = 1, max_length: int = 5000):
    """A trimmed string with length limits."""
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=min_length, max_length=max_length)]


Skills = list[text_of(1, 50)]

# ---------- Response envelopes ----------
T = TypeVar("T")


class ApiResponse(Schema, Generic[T]):
    success: bool = True
    data: T


class Page(Schema, Generic[T]):
    success: bool = True
    data: list[T]
    page: int
    limit: int
    total: int


# ---------- Auth and users ----------
class RegisterIn(Schema):
    full_name: text_of(2, 100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role: Role
    skills: Skills = []
    hourly_rate: MoneyIn = Field(default=Decimal(0), ge=0)
    invite_code: str | None = None


class LoginIn(Schema):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class UserUpdate(Schema):
    full_name: text_of(2, 100) | None = None
    skills: Skills | None = None
    hourly_rate: MoneyIn | None = Field(default=None, ge=0)


class UserPublic(Schema):
    id: UUID
    full_name: str
    role: Role
    skills: list[str]
    hourly_rate: Money
    on_time_rate: Money
    completed_count: int


class UserOut(UserPublic):
    email: EmailStr
    wallet_balance: Money
    locked_balance: Money
    created_at: datetime


class TokenOut(Schema):
    token: str
    user: UserOut


# ---------- AI planner and projects ----------
class AiPlanIn(Schema):
    title: text_of(5, 150)
    raw_description: text_of(20)
    total_budget: MoneyIn = Field(ge=10)


class MilestoneIn(Schema):
    step_order: int = Field(ge=1, le=4)
    title: text_of(1, 150)
    deliverable_criteria: text_of(1, 2000)
    amount: MoneyIn = Field(ge=1)
    due_date: datetime


class PlanStep(Schema):
    step_order: int
    title: str
    deliverable_criteria: str
    amount: Money
    due_date: datetime


class AiPlanOut(Schema):
    ai_summary: str
    required_skills: list[str]
    milestones: list[PlanStep]
    source: str  # "llm" or "fallback"


class ProjectCreate(Schema):
    title: text_of(5, 150)
    raw_description: text_of(20)
    ai_summary: str = ""
    required_skills: Skills = Field(min_length=1)
    total_budget: MoneyIn = Field(ge=10)
    milestones: list[MilestoneIn] = Field(min_length=3, max_length=4)


class MilestoneOut(Schema):
    id: UUID
    project_id: UUID
    step_order: int
    title: str
    deliverable_criteria: str
    amount: Money
    due_date: datetime
    status: MilestoneStatus
    submission_url: str | None
    submission_notes: str
    revision_feedback: str
    rejection_count: int
    submitted_at: datetime | None
    approved_at: datetime | None


class ProjectOut(Schema):
    id: UUID
    client_id: UUID
    hired_freelancer_id: UUID | None
    title: str
    raw_description: str
    ai_summary: str
    required_skills: list[str]
    total_budget: Money
    status: ProjectStatus
    created_at: datetime


class ProjectDetailOut(ProjectOut):
    milestones: list[MilestoneOut]


# ---------- Proposals ----------
class ProposalCreate(Schema):
    cover_letter: text_of(1)
    bid_amount: MoneyIn = Field(ge=10)
    estimated_days: int = Field(ge=1)


class PitchOut(Schema):
    cover_letter: str
    source: str


class ProposalOut(Schema):
    id: UUID
    project_id: UUID
    freelancer_id: UUID
    cover_letter: str
    bid_amount: Money
    estimated_days: int
    ai_match_score: int
    status: ProposalStatus
    created_at: datetime
    freelancer: UserPublic


class ProposalWithProject(ProposalOut):
    project: ProjectOut


# ---------- Milestone actions ----------
class DepositIn(Schema):
    amount: MoneyIn = Field(gt=0, le=1_000_000)


class FundIn(Schema):
    due_date: datetime | None = None


class SubmitIn(Schema):
    submission_url: HttpUrl
    submission_notes: text_of(0) = ""


class RejectIn(Schema):
    reason: text_of(20, 2000)


class EscalateIn(Schema):
    statement: text_of(1, 2000)


# ---------- Disputes ----------
class StatementIn(Schema):
    statement: text_of(1, 2000)


class VerdictIn(Schema):
    decision: Decision
    reviewer_verdict_notes: text_of(30, 3000)


class DisputeOut(Schema):
    id: UUID
    milestone_id: UUID
    project_id: UUID
    client_id: UUID
    freelancer_id: UUID
    reviewer_id: UUID | None
    trigger_reason: TriggerReason
    client_statement: str
    freelancer_statement: str
    status: DisputeStatus
    decision: Decision
    reviewer_verdict_notes: str
    resolved_at: datetime | None
    created_at: datetime


class DisputeDetailOut(DisputeOut):
    """The full case file a Reviewer reads before deciding."""
    milestone: MilestoneOut
    project: ProjectOut
    client: UserPublic
    freelancer: UserPublic


# ---------- Wallet ----------
class WalletOut(Schema):
    wallet_balance: Money
    locked_balance: Money
    pending_amount: Money = Decimal(0)


class TransactionOut(Schema):
    id: UUID
    project_id: UUID
    milestone_id: UUID | None
    from_user_id: UUID | None
    to_user_id: UUID | None
    type: TransactionType
    gross_amount: Money
    platform_fee: Money
    net_amount: Money
    created_at: datetime
