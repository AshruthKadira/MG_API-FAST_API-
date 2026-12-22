from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID
from urllib.parse import urlsplit
import re

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, field_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Detail = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)]
Money = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2, allow_inf_nan=False)]
Status = Literal["active", "inactive"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Record(BaseModel):
    id: UUID
    business_id: UUID
    created_at: datetime
    updated_at: datetime


class ClientInput(Input):
    name: Name
    phone: Detail | None = None
    alternate_phone: Detail | None = None
    email: Detail | None = None
    address: Detail | None = None
    city: Detail | None = None
    client_type: Detail | None = None
    source: Detail | None = None
    notes: Detail | None = None
    status: Status = "active"


class Client(ClientInput, Record):
    pass


class ClientContactInput(Input):
    client_id: UUID
    name: Name
    relationship: Detail | None = None
    phone: Detail | None = None
    email: Detail | None = None


class ClientContact(ClientContactInput, Record):
    pass


class ClientAliasInput(Input):
    client_id: UUID
    alias: Name
    is_verified: bool = False


class ClientAlias(ClientAliasInput, Record):
    pass


class VendorInput(Input):
    name: Name
    phone: Detail | None = None
    email: Detail | None = None
    address: Detail | None = None
    gst_number: Detail | None = None
    vendor_type: Detail | None = None
    notes: Detail | None = None
    status: Status = "active"


class Vendor(VendorInput, Record):
    pass


class VendorAliasInput(Input):
    vendor_id: UUID
    alias: Name
    is_verified: bool = False


class VendorAlias(VendorAliasInput, Record):
    pass


class ProjectInput(Input):
    client_id: UUID
    project_name: Name
    project_code: Name
    description: Detail | None = None
    project_type: Detail | None = None
    site_address: Detail | None = None
    area: Detail | None = None
    city: Detail | None = None
    location_url: Detail | None = None
    start_date: date | None = None
    expected_end_date: date | None = None
    actual_end_date: date | None = None
    estimated_value: Money | None = None
    final_value: Money | None = None
    status: Status = "active"
    project_stage: Literal["planning", "quotation", "confirmed", "in_progress", "on_hold", "completed", "cancelled"] = "planning"
    notes: Detail | None = None


class ProjectWrite(ProjectInput):
    @field_validator("location_url")
    @classmethod
    def maps_link(cls, value):
        if not value:
            return None
        url = urlsplit(value)
        host = (url.hostname or "").lower()
        google = re.fullmatch(r"(?:(?:www|maps)\.)?google\.(?:com|[a-z]{2}|co\.[a-z]{2}|com\.[a-z]{2})", host)
        if (url.scheme in ("http", "https") and url.netloc.lower() == host and "\\" not in value and
                (host in ("maps.apple", "maps.apple.com", "maps.app.goo.gl") or host.endswith(".maps.apple") or
                 (host == "goo.gl" and url.path.startswith("/maps/")) or
                 (google and (host.startswith("maps.") or url.path == "/maps" or url.path.startswith("/maps/"))))):
            return value
        raise ValueError("Enter a Google Maps or Apple Maps link")


class Project(ProjectInput, Record):
    pass


class ProjectMilestoneInput(Input):
    project_id: UUID
    title: Name
    description: Detail | None = None
    status: Literal["pending", "in_progress", "completed", "cancelled"] = "pending"
    due_date: date | None = None


class ProjectMilestone(ProjectMilestoneInput, Record):
    completed_at: datetime | None


class ProjectAliasInput(Input):
    project_id: UUID
    alias: Name
    alias_type: Literal["nickname", "location", "historical_code"] = "nickname"
    is_verified: bool = False


class ProjectAlias(ProjectAliasInput, Record):
    pass


class WorkforceInput(Input):
    full_name: Name
    workforce_type: Literal["employee", "contractor"]
    phone: Detail | None = None
    alternate_phone: Detail | None = None
    address: Detail | None = None
    specialization: Detail | None = None
    notes: Detail | None = None
    joining_date: date | None = None
    status: Status = "active"


class WorkforceMember(WorkforceInput, Record):
    pass


class EngagementInput(Input):
    project_id: UUID
    workforce_id: UUID
    agreed_amount: Money
    work_description: Detail | None = None
    status: Literal["active", "completed", "cancelled"] = "active"
    notes: Detail | None = None
    start_date: date | None = None
    expected_end_date: date | None = None
    actual_end_date: date | None = None


class Engagement(EngagementInput, Record):
    pass


class EmployeeInput(Input):
    designation: Detail | None = None
    monthly_salary: Money | None = None
    employment_start_date: date | None = None
    notes: Detail | None = None


class EmployeeDetails(EmployeeInput, Record):
    workforce_id: UUID
    status: Status


class ContractorInput(Input):
    work_category: Detail | None = None
    payment_basis: Literal["per_project","per_day","per_unit","fixed_amount"] | None = None
    default_rate: Money | None = None
    notes: Detail | None = None


class ContractorDetails(ContractorInput, Record):
    workforce_id: UUID
    status: Status


class WorkerAliasInput(Input):
    workforce_id: UUID
    alias: Name
    is_verified: bool = False


class WorkerAlias(WorkerAliasInput, Record):
    pass


class AssignmentInput(Input):
    project_id: UUID
    workforce_id: UUID
    role: Name
    assigned_date: date
    end_date: date | None = None
    status: Literal["assigned","active","completed","cancelled"] = "assigned"


class Assignment(AssignmentInput, Record):
    pass


class AttendanceInput(Input):
    workforce_id: UUID
    project_id: UUID | None = None
    attendance_date: date
    check_in: AwareDatetime | None = None
    check_out: AwareDatetime | None = None
    status: Literal["present","absent","half_day","leave","holiday"]
    break_minutes: int = Field(default=0, ge=0, le=2147483647)
    notes: Detail | None = None


class Attendance(AttendanceInput, Record):
    recorded_by: UUID | None


class CategoryInput(Input):
    name: Name
    transaction_type: Literal["money_in","money_out"]
    requires_client: bool = False
    requires_project: bool = False
    requires_workforce: bool = False
    requires_vendor: bool = False
    description: Detail | None = None
    is_active: bool = True


class Category(CategoryInput, Record):
    pass


class EventInput(Input):
    title: Name
    event_type: Name
    event_date: AwareDatetime
    description: Detail | None = None
    client_id: UUID | None = None
    project_id: UUID | None = None


class EventParticipantSummary(BaseModel):
    workforce_id: UUID
    full_name: Name
    participation_role: Name


class Event(EventInput, Record):
    created_by: UUID | None
    participants: list[EventParticipantSummary] = Field(default_factory=list)


class ParticipantInput(Input):
    event_id: UUID
    workforce_id: UUID
    participation_role: Name


class Participant(ParticipantInput, Record):
    pass


class ReminderInput(Input):
    title: Name
    due_date: AwareDatetime
    description: Detail | None = None
    priority: Literal["low","normal","high"] = "normal"
    status: Literal["pending","completed","cancelled"] = "pending"
    client_id: UUID | None = None
    project_id: UUID | None = None
    workforce_id: UUID | None = None
    assigned_to: UUID | None = None


class Reminder(ReminderInput, Record):
    completed_at: datetime | None
    created_by: UUID | None
