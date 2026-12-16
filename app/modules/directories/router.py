from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel

from ...core.auth import current_user
from ...core.business_access import business_cursor
from . import schemas
from .repository import DirectoryRepository

router = APIRouter(prefix="/api/v1/businesses/{business_id}")
User = Annotated[UUID, Depends(current_user)]


@router.get("/members")
def business_members(business_id: UUID, user_id: User, limit: Annotated[int, Query(ge=1, le=100)] = 25,
                     offset: Annotated[int, Query(ge=0)] = 0):
    with business_cursor(business_id, user_id) as cursor:
        cursor.execute("""SELECT p.id,p.full_name FROM public.business_members m
            JOIN public.user_profiles p ON p.id=m.user_id WHERE m.business_id=%s AND m.is_active
            ORDER BY lower(p.full_name), p.id LIMIT %s OFFSET %s""", (str(business_id),limit,offset))
        return cursor.fetchall()


def register_directory(
    path: str, table: str, search_column: str, payload: type[BaseModel], record: type[BaseModel],
):
    repo = DirectoryRepository(table, tuple(record.model_fields), search_column)
    feature = APIRouter(prefix=f"/{path}", tags=[path])

    @feature.get("", response_model=list[record], name=f"list_{table}")
    def list_records(
        business_id: UUID, user_id: User,
        q: Annotated[str, Query(max_length=200)] = "",
        status: Annotated[str | None, Query(max_length=32)] = None,
        client_id: UUID | None = None,
        vendor_id: UUID | None = None,
        project_id: UUID | None = None,
        workforce_id: UUID | None = None,
        event_id: UUID | None = None,
        limit: Annotated[int, Query(ge=1, le=100)] = 25,
        offset: Annotated[int, Query(ge=0)] = 0,
    ):
        with business_cursor(business_id, user_id) as cursor:
            filters = {"status": status, "client_id": client_id, "vendor_id": vendor_id, "project_id": project_id}
            filters.update(workforce_id=workforce_id, event_id=event_id)
            return repo.list(cursor, business_id, q.strip(), filters, limit, offset)

    @feature.post("", response_model=record, status_code=201, name=f"create_{table}")
    def create_record(business_id: UUID, body: payload, user_id: User):
        with business_cursor(business_id, user_id) as cursor:
            return repo.create(cursor, business_id, body.model_dump(mode="json"))

    @feature.get("/{record_id}", response_model=record, name=f"get_{table}")
    def get_record(business_id: UUID, record_id: UUID, user_id: User):
        with business_cursor(business_id, user_id) as cursor:
            return repo.get(cursor, business_id, record_id)

    @feature.put("/{record_id}", response_model=record, name=f"replace_{table}")
    def replace_record(business_id: UUID, record_id: UUID, body: payload, user_id: User):
        with business_cursor(business_id, user_id) as cursor:
            return repo.replace(cursor, business_id, record_id, body.model_dump(mode="json"))

    @feature.delete("/{record_id}", status_code=204, name=f"delete_{table}")
    def delete_record(business_id: UUID, record_id: UUID, user_id: User):
        with business_cursor(business_id, user_id) as cursor:
            repo.delete(cursor, business_id, record_id)
        return Response(status_code=204)

    if table in {"employee_details", "contractor_details"}:
        feature.routes[:] = [route for route in feature.routes if route.methods <= {"GET", "PUT"}]
    router.include_router(feature)


register_directory("clients", "clients", "name", schemas.ClientInput, schemas.Client)
register_directory("client-contacts", "client_contacts", "name", schemas.ClientContactInput, schemas.ClientContact)
register_directory("client-aliases", "client_aliases", "alias", schemas.ClientAliasInput, schemas.ClientAlias)
register_directory("vendors", "vendors", "name", schemas.VendorInput, schemas.Vendor)
register_directory("vendor-aliases", "vendor_aliases", "alias", schemas.VendorAliasInput, schemas.VendorAlias)
register_directory("projects", "projects", "project_name", schemas.ProjectWrite, schemas.Project)
register_directory(
    "project-milestones", "project_milestones", "title", schemas.ProjectMilestoneInput, schemas.ProjectMilestone,
)
register_directory("project-aliases", "project_aliases", "alias", schemas.ProjectAliasInput, schemas.ProjectAlias)
register_directory("workforce", "workforce", "full_name", schemas.WorkforceInput, schemas.WorkforceMember)
register_directory("employee-details", "employee_details", "status", schemas.EmployeeInput, schemas.EmployeeDetails)
register_directory("contractor-details", "contractor_details", "status", schemas.ContractorInput, schemas.ContractorDetails)
register_directory("workforce-aliases", "workforce_aliases", "alias", schemas.WorkerAliasInput, schemas.WorkerAlias)
register_directory("attendance", "workforce_attendance", "status", schemas.AttendanceInput, schemas.Attendance)
register_directory("assignments", "project_assignments", "role", schemas.AssignmentInput, schemas.Assignment)
register_directory("categories", "transaction_categories", "name", schemas.CategoryInput, schemas.Category)
register_directory("events", "events", "title", schemas.EventInput, schemas.Event)
register_directory("event-participants", "event_participants", "participation_role", schemas.ParticipantInput, schemas.Participant)
register_directory("reminders", "reminders", "title", schemas.ReminderInput, schemas.Reminder)
register_directory(
    "contractor-engagements", "contractor_engagements", "status", schemas.EngagementInput, schemas.Engagement,
)
