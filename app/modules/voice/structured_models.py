"""The only structured business updates accepted from Aarti's callback."""

from datetime import date, time as LocalTime
from typing import Annotated, Literal
import re

from pydantic import Field, StrictBool, TypeAdapter, field_validator, model_validator

from ..directories.schemas import Detail, Input, Money, Name


Direction = Literal["money_in", "money_out"]
Stage = Literal["planning", "quotation", "confirmed", "in_progress", "on_hold", "completed", "cancelled"]
MilestoneStatus = Literal["pending", "in_progress", "completed", "cancelled"]
AttendanceStatus = Literal["present", "absent", "half_day", "leave", "holiday"]


class ConfirmedUpdate(Input):
    confirmed: StrictBool


class EventUpdate(ConfirmedUpdate):
    kind: Literal["event"]
    title: Name
    event_type: Literal["planned_site_visit", "planned_work", "site_visit", "meeting", "owner_plan",
                        "completed_work", "quotation", "client_onboarding", "other"]
    day: date | None = None
    time: LocalTime | None = None
    project: Name | None = None
    client: Name | None = None
    workers: list[Name] = Field(default_factory=list, max_length=50)
    owner_activity: StrictBool = False
    location: Detail | None = None
    description: Detail | None = None

    @field_validator("time")
    @classmethod
    def local_time(cls, value):
        if value is not None and value.tzinfo is not None:
            raise ValueError("Use India-local event time")
        return value


class ProjectProgress(ConfirmedUpdate):
    kind: Literal["project_progress"]
    project: Name
    progress: Detail | None = None
    remaining_work: Detail | None = None
    stage: Stage | None = None
    expected_end_date: date | None = None
    actual_end_date: date | None = None


class MilestoneUpdate(ConfirmedUpdate):
    kind: Literal["milestone"]
    project: Name
    title: Name
    status: MilestoneStatus | None = None
    due_date: date | None = None
    description: Detail | None = None
    is_new: StrictBool = False


class AttendanceUpdate(ConfirmedUpdate):
    kind: Literal["attendance"]
    worker: Name
    day: date | None = None
    project: Name | None = None
    status: AttendanceStatus
    check_in: LocalTime | None = None
    check_out: LocalTime | None = None
    notes: Detail | None = None

    @field_validator("check_in", "check_out")
    @classmethod
    def local_time(cls, value):
        if value is not None and value.tzinfo is not None:
            raise ValueError("Use India-local attendance time")
        return value


class AssignmentUpdate(ConfirmedUpdate):
    kind: Literal["assignment"]
    worker: Name
    project: Name
    role: Name
    assigned_date: date | None = None
    end_date: date | None = None


class ClientUpdate(ConfirmedUpdate):
    kind: Literal["new_client"]
    newly_onboarded: StrictBool
    name: Name
    phone: Detail | None = None
    email: Detail | None = None
    city: Detail | None = None
    notes: Detail | None = None


class NewProjectUpdate(ConfirmedUpdate):
    kind: Literal["new_project"]
    is_new: StrictBool
    name: Name
    code: Name
    client: Name
    stage: Stage | None = None
    area: Detail | None = None
    city: Detail | None = None
    site_address: Detail | None = None
    description: Detail | None = None


class ReminderUpdate(ConfirmedUpdate):
    kind: Literal["reminder"]
    title: Name
    due_date: date
    due_time: LocalTime | None = None
    project: Name | None = None
    client: Name | None = None
    worker: Name | None = None
    priority: Literal["low", "normal", "high"] = "normal"
    description: Detail | None = None

    @field_validator("due_time")
    @classmethod
    def local_time(cls, value):
        if value is not None and value.tzinfo is not None:
            raise ValueError("Use India-local reminder time")
        return value


class PaymentContext(Input):
    amount: Annotated[Money, Field(gt=0)] | None = None
    transaction_type: Direction | None = None
    category: Name | None = None
    client: Name | None = None
    project: Name | None = None
    workforce: Name | None = None
    vendor: Name | None = None
    description: Detail | None = None
    notes: Detail | None = None
    payment_method: Name | None = None

    @field_validator("amount", mode="before")
    @classmethod
    def exact_amount(cls, value):
        if value is not None and (isinstance(value, bool) or
                                  not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", str(value))):
            raise ValueError("Supply an exact INR number with at most two decimal places")
        return value

    @field_validator("description", "notes")
    @classmethod
    def meaningful_text(cls, value):
        return value or None


class PaymentReference(Input):
    """A recorded payment can also be matched using independently confirmed transcript facts."""
    amount: Money | None = None
    counterparty: Name | None = None
    day: date | None = None
    time: LocalTime | None = None
    transaction_type: Direction | None = None

    @field_validator("amount", mode="before")
    @classmethod
    def exact_amount(cls, value):
        return PaymentContext.exact_amount(value)

    @model_validator(mode="after")
    def sufficient_identity(self):
        if self.time is not None and (self.day is None or self.time.tzinfo is not None):
            raise ValueError("A recorded time needs its India-local date")
        if not ((self.amount is not None and (self.counterparty or self.time)) or (self.counterparty and self.time)):
            raise ValueError("A payment needs its position or recorded amount and counterparty/exact date and time")
        return self


class TransactionUpdate(ConfirmedUpdate):
    kind: Literal["transaction_context"]
    transaction_position: int | None = Field(default=None, ge=1, strict=True)
    question_position: int | None = Field(default=None, ge=1, le=5, strict=True)
    payment_reference: PaymentReference | None = None
    changes: PaymentContext

    @model_validator(mode="after")
    def one_position(self):
        if sum(value is not None for value in (self.transaction_position, self.question_position, self.payment_reference)) != 1:
            raise ValueError("Supply exactly one call-local position or recorded payment reference")
        if not self.changes.model_dump(exclude_none=True):
            raise ValueError("Supply at least one confirmed field")
        return self


class NewPaymentUpdate(ConfirmedUpdate, PaymentContext):
    kind: Literal["new_transaction"]
    unrecorded: StrictBool
    amount: Annotated[Money, Field(gt=0)]
    transaction_type: Direction
    day: date | None = None
    time: LocalTime | None = None
    counterparty: Name | None = None

    @field_validator("time")
    @classmethod
    def local_time(cls, value):
        if value is not None and value.tzinfo is not None:
            raise ValueError("Use India-local payment time")
        return value


Update = Annotated[EventUpdate | ProjectProgress | MilestoneUpdate | AttendanceUpdate | AssignmentUpdate |
                   ClientUpdate | NewProjectUpdate | ReminderUpdate | TransactionUpdate | NewPaymentUpdate,
                   Field(discriminator="kind")]
UPDATE_ADAPTER = TypeAdapter(Update)
