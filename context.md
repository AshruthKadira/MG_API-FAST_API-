# Mahendra OS — Engineering and Database Context

**Business:** Mahendra Interiors

**Purpose:** Repository context for developers and coding assistants working on the existing FastAPI backend.

**Status:** Architecture, local implementation evidence and release plan. Hosted verification is tracked separately.

**Last updated:** 2026-12-16

---

## 0. Mandatory repository workflow — read before doing any work

`context.md` is the living source of truth for the intended architecture, business requirements, implementation state, decisions and change history. This workflow is mandatory for all human developers and coding assistants working on this repository.

### Before starting any task (required)

1. Read the entire latest root-level `context.md` at the beginning of every task, including follow-up tasks and resumed sessions. Do not rely on remembered context or read only the change log.
2. Review the current architecture, non-negotiable decisions, open risks and most recent log entries. Inspect the relevant source code, configuration and tests to verify the actual implementation state.
3. If the requested work conflicts with an existing decision, identify the conflict. Follow the owner's latest explicit instruction where it resolves the conflict; otherwise obtain clarification before making the conflicting change.
4. If `context.md` is missing or unreadable, do not begin implementation. Report the blocker and request access or restoration of the file.

### During implementation (required)

- Record all material technical and business decisions, including changes in scope, schema, API contracts, dependencies, authentication, infrastructure, storage, configuration and integration behavior.
- Track every repository change, including code, migrations, tests, configuration, documentation, refactors, fixes and reversals. One log entry per task may group related changes, but must identify every changed file and what changed; do not log every keystroke.
- Preserve the existing production safety rules. Logging a proposed change does not authorize executing it.
- Never place passwords, tokens, API keys, connection strings containing credentials, sensitive transaction contents or unnecessary personal data in this file.

### Before completing any task (required)

1. Update the relevant sections of `context.md` so that the current design, implementation status, open issues and future plans remain accurate. Do not merely append a log entry when the main documentation has become stale.
2. Append a dated entry to Section 19 (Decision and Change Log). Record decisions, rationale, affected files/modules, database/API impact, environment, validation evidence, status and remaining work. Record proposed, rejected, failed, deferred and rolled-back decisions distinctly from implemented changes. If no files changed but a decision or investigation took place, log its outcome and explicitly say that no implementation changes were made.
3. Run relevant checks where available and record actual results. Mark checks not run or unavailable explicitly; do not describe unverified work as tested or deployed.
4. Update the `Last updated` date at the top and include the `context.md` update in the same commit or pull request as the corresponding implementation, when using Git. Never commit or deploy solely because this document instructs you to log work; respect the owner's authorization and repository workflow.
5. Review the final diff and ensure the change log matches it, including migrations and documentation. The log must explicitly note the accompanying `context.md` update; no recursive log entry is needed for the log entry itself.

**Definition of done:** A task involving a decision or repository change is not complete until its documentation and change log are updated. If the file cannot be updated, report that limitation rather than claiming the task is complete.

**Repository enforcement:** The root-level `AGENTS.md` should point all coding assistants to this mandatory workflow. Tools that do not automatically load `AGENTS.md` must be configured to read it or `context.md` explicitly. Documentation alone cannot guarantee compliance; an optional CI check can enforce that pull requests changing tracked files also update `context.md`, while human review verifies log accuracy.

---

## 1. Product objective

Mahendra Interiors is a residential interiors and construction business working with glass, aluminium profiles, UPVC windows, carpentry, hardware and related installation services. The owner currently manages much of the business context informally, including project codes, worker names, payment purposes and site locations.

Mahendra OS will be an internal business operations application for managing clients, projects, employees, individual project-based contractors, vendors, financial transactions, workforce attendance, business events, documents and reminders.

The main objective is to capture accurate structured business data with minimal effort from the owner, automatically associate transactions with business entities, and make incomplete or uncertain transactions easy to review.

The website is for daily operations, not deep business analytics. Advanced reporting and analysis will eventually be handled in Power BI connected to PostgreSQL.

## 2. Existing infrastructure and current state

| Component | Current state |
|---|---|
| Transaction acquisition | Apple Shortcuts on the business owner's iPhone; payment receipt and transaction context capture |
| Backend | Existing Python FastAPI server deployed on Azure; currently intended to support receipt OCR and transaction ingestion. End-to-end production workflow still needs to be verified before changes. |
| Receipt extraction | Existing Azure OCR-based workflow; preserve and regression-test current request/response contracts and extraction logic |
| Database | Supabase-hosted PostgreSQL; existing production `public.transactions_live` table |
| Local decision model | Laya server running on an Acer laptop with Lubuntu, 6 GB RAM and a low-powered dual-core processor |
| Frontend | Angular preview and authenticated live modes. Live screens cover clients, projects, workforce, attendance, vendors, events, reminders, documents, categories, ledger review, agent questions and audit history. Home provides navigation. |
| Authentication | Supabase JWT verification and the active membership profile endpoint work in local tests. Angular includes a recovery flow. Hosted verification, recovery email delivery and user provisioning remain pending. |
| File storage | Private Azure Blob for receipts, documents and transaction attachments. Database queues persist bytes until delivery. Hosted access and recovery rehearsal remain pending. |
| Deep analytics | Power BI planned for a later phase |
| Voice agents | Confirmed on the product roadmap. Timing and provider are open. |

### Last observed production database state

A previous read-only Supabase inspection returned:

- `public.transactions_live` was populated and had an integer identity primary key.
- `public.transactions` was empty and had a different schema.
- RLS was disabled on both tables at the time of inspection. Recheck actual grants and RLS before deployment; do not blindly enable policies that break existing ingestion.
- Some historical transactions lacked a message. Existing messages included repeated combinations of project, workforce and payment-purpose terms.

These are historical observations, not a current database health check. Do not assume row counts, grants or deployment status are unchanged. No migration or production modification is authorized merely by the presence of this document.

## 3. Non-negotiable architecture decisions

1. Extend the existing FastAPI server into the main application backend. Use a modular monolith rather than introducing unnecessary microservices.
2. Keep `transactions_live` as the single financial transaction ledger. Preserve its existing name, integer primary key, columns and historical records. Do not introduce a second normalized transaction table or a raw-to-normalized duplication pipeline.
3. Review the empty legacy `transactions` table and its dependencies separately. Do not drop, rename or reuse it without explicit approval.
4. Maintain backward compatibility with the existing Apple Shortcuts and OCR ingestion workflow.
5. All new development and migrations must be tested in an isolated non-production environment before production deployment.
6. Use deterministic Python parsing and database lookups, with Laya for ambiguous classification. No generative LLM, vector database or active conversational voice agent in the current implementation.
7. Employees and contractors are both workforce members. A contractor is an individual engaged for project work, not necessarily a company. Vendors are suppliers and are managed separately.
8. Preserve the original transaction `message` and imported receipt data. Classification must enrich business context rather than overwrite original evidence.
9. Required transaction context depends on its category; NULL does not always mean incomplete.
10. Use PostgreSQL-triggered audit logs for business data changes. Keep business events separate from audit history.
11. Use aliases to resolve informal names; never silently merge distinct entities or automatically trust unverified aliases.
12. Use one business-scoped `ai_clarifications` repository for questions from future agents. Resolving a question validates the target and writes the answer and business change atomically. Conversational voice, deep analytics and standup session tables remain future work.

## 4. Target system architecture

```mermaid
flowchart TD
    IOS[Apple Shortcuts] --> API[Azure FastAPI backend]
    UI[Angular operations website] <-->|Authenticated API| API
    AUTH[Supabase Auth] --> UI
    AUTH --> API
    API <--> DB[(Supabase PostgreSQL)]
    API --> PARSER[Python message parser and alias matcher]
    DB --> CTX[Business context builder]
    CTX --> LAYA[Laya local decision server]
    PARSER --> LAYA
    LAYA --> API
    API <--> FILES[(Private file storage including Azure Blob for receipts)]
    DB --> AUDIT[(Audit logs)]
    DB -. Future read-only reporting .-> BI[Power BI]
    DB -. Future .-> VOICE[Daily voice standup]
    VOICE -. Confirmed context via API .-> API
```

Laya inference must be asynchronous relative to receipt ingestion. An unavailable or slow local server must not prevent new transactions from being saved. Use a durable database-backed pending/retry mechanism initially; decide whether a separate queue is needed only after testing actual requirements.

## 5. Target database schema — 27 application tables

The following is the logical target schema, not executable SQL. It includes the existing `transactions_live` table. Supabase system tables such as `auth.users` and the unused legacy `public.transactions` are excluded from the count.

### 5.1 Naming and type conventions

- PostgreSQL `snake_case` identifiers; UUID primary keys for new entities, typically with `gen_random_uuid()` defaults.
- Preserve the existing integer identity key on `transactions_live`; any FK to it must be integer.
- Currency: `numeric(14,2)` for new monetary columns; do not change the existing amount type without a migration assessment.
- Use `timestamptz` for new event timestamps, `date` for calendar dates, `text` for names and phone numbers, and `jsonb` for structured metadata.
- Preserve existing timestamp-without-time-zone columns until their timezone semantics are confirmed. Use Asia/Kolkata for business-day reporting where appropriate; do not silently reinterpret historical timestamps.
- New required fields on legacy rows must be introduced using safe defaults or nullable columns followed by validated backfills.
- FK means foreign key; PK means primary key; UQ means unique. Explicit optional fields may be NULL. Final nullability, defaults, deletion behavior and indexes must be reviewed in migrations.
- `created_at` defaults to current time on new tables; `updated_at` maintained consistently by backend or database triggers where present.
- Business-owned records must be scoped to the correct business either directly via `business_id` or through a mandatory parent relationship. Enforce same-business references; ordinary FKs alone do not guarantee this.

### 5.2 Business and authentication (3)

#### `businesses`

| Column | Type / constraint |
|---|---|
| id | uuid PK |
| name | text |
| phone, email, address, gst_number | text, optional |
| created_at | timestamptz |

#### `user_profiles`

| Column | Type / constraint |
|---|---|
| id | uuid PK, FK to `auth.users.id` |
| full_name | text |
| phone, avatar_url | text, optional |
| created_at | timestamptz |

#### `business_members`

| Column | Type / constraint |
|---|---|
| id | uuid PK |
| business_id | uuid FK to businesses |
| user_id | uuid FK to user_profiles |
| role | text: owner, admin |
| is_active | boolean |
| created_at | timestamptz |

Unique `(business_id, user_id)`. Membership determines authorization, not an editable frontend role or user metadata claim.

Active owners and admins have equal create, read, update and delete permissions on supported business resources in their own business. The existing membership Data API remains read-only to browser roles. Business CRUD endpoints enforce the same tenant boundary for both roles.

The business membership migration defines these three tables. Authenticated SQL roles can read their own profile, their own active memberships and the associated businesses. Trusted backend and provisioning roles handle writes. Verify grants and RLS in hosted staging before deployment.

### 5.3 Clients (3)

The directory migrations implement clients, contacts, client aliases, projects, milestones, project aliases, workforce, agreements and audit history. The site operations migration adds workforce subtypes, aliases, assignments and attendance.

#### `clients`

- `id` uuid PK; `business_id` uuid FK.
- `name`, `phone`, `alternate_phone`, `email`, `address`, `city`, `client_type`, `source`, `notes` text.
- `status` text CHECK active/inactive.
- `created_at`, `updated_at` timestamptz.

#### `client_contacts`

- `id` uuid PK; `client_id` uuid FK.
- `name`, `relationship`, `phone`, `email` text.

#### `client_aliases`

- `id` uuid PK; `client_id` uuid FK.
- `alias` text; `is_verified` boolean; `created_at` timestamptz.

### 5.4 Projects (3)

#### `projects`

| Column | Type / constraint |
|---|---|
| id | uuid PK |
| business_id | uuid FK |
| client_id | uuid FK to clients |
| project_name | text |
| project_code | text, unique within business |
| description, project_type | text |
| site_address, area, city | text |
| location_url | text, nullable; Google Maps or Apple Maps URL |
| start_date, expected_end_date, actual_end_date | date |
| estimated_value, final_value | numeric(14,2) |
| status | text: active or inactive |
| project_stage | text: planning, quotation, confirmed, in_progress, on_hold, completed, cancelled |
| notes | text |
| created_at, updated_at | timestamptz |

Project `status` expresses whether it is currently relevant/active; `project_stage` describes lifecycle. A completed project may remain active while financial matters are still being resolved. Area is a locality, not a measurement of floor space.

#### `project_milestones`

- `id` uuid PK; `project_id` uuid FK.
- `title`, `description`, `status` text; `due_date` date; `completed_at` timestamptz nullable.
- Suggested status: pending, in_progress, completed, cancelled.

The milestone table uses a same-business project foreign key. PostgreSQL sets the completion timestamp on transition to completed, retains it during edits to completed milestones, and clears it when a milestone reopens.

#### `project_aliases`

- `id` uuid PK; `project_id` uuid FK.
- `alias` text; `alias_type` text (e.g. nickname, location, historical_code); `is_verified` boolean; `created_at` timestamptz.

Project aliases default to unverified. The database rejects case-insensitive duplicates on the same project. Aliases shared across different projects are allowed and require disambiguation before automatic use.

### 5.5 Workforce, assignments and attendance (7)

#### `workforce`

- `id` uuid PK; `business_id` uuid FK.
- `full_name`, `phone`, `alternate_phone`, `address`, `specialization`, `notes` text.
- `workforce_type` text CHECK employee/contractor.
- `joining_date` date; `status` text CHECK active/inactive.
- `created_at`, `updated_at` timestamptz.

#### `employee_details`

- `id` uuid PK; `workforce_id` uuid FK UQ.
- `designation` text; `monthly_salary` numeric(14,2); `employment_start_date` date.
- `status` text CHECK active/inactive; `notes` text.

#### `contractor_details`

- `id` uuid PK; `workforce_id` uuid FK UQ.
- `work_category`, `payment_basis` text (per_project, per_day, per_unit, fixed_amount, as applicable).
- `default_rate` numeric(14,2) nullable; `status` text CHECK active/inactive; `notes` text.

Each workforce row has exactly one matching detail row. Generated keys, deferred foreign keys and a synchronization trigger enforce subtype and status at commit, including direct SQL writes. Active workforce members are associated with the business. Active employees are currently employed and active contractors are available for engagement. The parent owns status changes. A change of type can replace an empty profile. Populated details and linked agreements are protected.

#### `workforce_aliases`

- `id` uuid PK; `workforce_id` uuid FK.
- `alias` text; `is_verified` boolean; `created_at` timestamptz.

#### `project_assignments`

- `id` uuid PK; `project_id` uuid FK; `workforce_id` uuid FK.
- `role` text; `assigned_date`, `end_date` date; `status` text (assigned, active, completed, cancelled).

One table connects projects to both employees and contractors. A workforce member can be assigned to multiple projects. Retain assignment history.

#### `contractor_engagements`

- `id` uuid PK; `project_id` uuid FK; `workforce_id` uuid FK.
- `agreed_amount` numeric(14,2); `work_description`, `status`, `notes` text.
- `start_date`, `expected_end_date`, `actual_end_date` date.
- `created_at`, `updated_at` timestamptz.

Only contractor workforce records may have engagements. Allow one agreement per contractor per project and enforce UNIQUE `(project_id, workforce_id)` in the engagement migration. Actual contractor payment totals will use eligible ledger entries after the payment categories and allocation rules are agreed. Outstanding amount = agreed amount minus eligible recorded payments, with historical/opening balances reconciled where necessary.

#### `workforce_attendance`

- `id` uuid PK; `business_id` uuid FK; `workforce_id` uuid FK; `project_id` uuid FK nullable.
- `attendance_date` date; `check_in`, `check_out` timestamptz nullable.
- `status` text (present, absent, half_day, leave, holiday).
- `break_minutes` integer; `notes` text; `recorded_by` uuid FK to user_profiles nullable.
- `created_at`, `updated_at` timestamptz.

PostgreSQL excludes overlapping sessions per person, including across sites. Shifts with timestamps use Asia/Kolkata for the attendance date and can cross midnight. An open check-in reserves the interval until checkout. A date-only record covers the day. Present and half-day entries require a project. Breaks cannot exceed the shift duration. Angular calculates net hours when both times are known. Contractor absence requires an explicit record.

### 5.6 Vendors (2)

Vendor and vendor alias migrations, FastAPI routes and authenticated Angular forms support directory management and audit history.

#### `vendors`

- `id` uuid PK; `business_id` uuid FK.
- `name`, `phone`, `email`, `address`, `gst_number`, `vendor_type`, `notes` text.
- `status` text active/inactive; `created_at` timestamptz.

Vendors supply materials or services, e.g. glass, hardware, plywood, laminate, aluminium and transport. They may be individuals or companies, but are separate from the workforce in this model.

#### `vendor_aliases`

- `id` uuid PK; `vendor_id` uuid FK.
- `alias` text; `is_verified` boolean; `created_at` timestamptz.

### 5.7 Financial operations (3)

#### `transaction_categories`

- `id` uuid PK; `business_id` uuid FK.
- `name`, `description` text; `transaction_type` text (money_in/money_out).
- `requires_client`, `requires_project`, `requires_workforce`, `requires_vendor` boolean.
- `is_active` boolean.

A category identifies payment purpose and required entity links. The database enforces unique names per business and direction, derives a missing direction from the category, and rejects contradictory directions. Deactivating a category preserves historical links and prevents new assignments.

#### `transactions_live` — existing ledger, extend in place

**Existing columns observed in Supabase (preserve):**

| Column | Observed PostgreSQL type |
|---|---|
| id | integer, identity ALWAYS, PK |
| date_of_transaction | timestamp without time zone |
| receiver_name | text |
| receiver_bank | text |
| message | text |
| transaction_number | text |
| sent_from | text |
| utr | text |
| receiver_phone_number | text |
| amount | numeric |
| upi_method | text |
| confidence | numeric |
| created_at | timestamp without time zone (default CURRENT_TIMESTAMP) |

**Additional columns in the local ledger migration:**

| Column | Type | Purpose |
|---|---|---|
| business_id | uuid FK | Business ownership; backfill safely |
| client_id | uuid FK nullable | Client association |
| project_id | uuid FK nullable | Project association |
| workforce_id | uuid FK nullable | Employee or contractor association |
| vendor_id | uuid FK nullable | Vendor association |
| category_id | uuid FK nullable | Transaction category |
| transaction_type | text | money_in or money_out; nullable until verified on legacy data |
| payment_method | text | UPI, cash, bank transfer, cheque, card, other |
| source | text | apple_shortcuts, manual, bank_import or other ingestion source |
| context_status | text | pending, processing, partial, needs_review, complete, failed |
| classification_method | text nullable | rule_based, laya, manual, hybrid; future voice_agent |
| classification_confidence | jsonb nullable | Per-field model scores; not OCR confidence |
| classified_at | timestamptz nullable | Last classification attempt/result timestamp |
| verified_by | uuid FK nullable | User who confirmed context |
| verified_at | timestamptz nullable | Human verification time |
| notes | text nullable | Additional or corrected business context; preserve original message |
| created_by | uuid FK nullable | User who created record, when available |
| updated_at | timestamptz | Last modification |

**Rules:**

- Do not add `raw_message`, `source_transaction_id`, `transaction_date` or `contractor_engagement_id` as redundant fields.
- Preserve existing `confidence` until the OCR pipeline's use of it is confirmed. Laya confidence is separate.
- Record positive amounts and explicit direction for new validated records. Inspect legacy nulls, zero values and direction before enforcing constraints. Never infer that every historical record is money_out without evidence.
- Confirm idempotency keys and duplicate semantics of transaction_number/UTR before adding uniqueness constraints. Manual cash entries may not have either identifier.
- Project selection implies the project's client. Derive/validate `client_id` rather than allow conflicting independently predicted values. Client-only transactions may have no project if category permits it.
- Store verified links only; unresolved predictions may be returned for review without assigning incorrect IDs. Per-field scores and status must not substitute for referential/business validation.
- Never allow automated reclassification to overwrite human-confirmed context silently. Decide how to preserve field-level verification/provenance if partial confirmation is required; row-level verification alone may not suffice.
- Current schema assumes a transaction relates to at most one project, workforce member and vendor. Payments covering multiple entities may require an allocation table in the future; do not double-count by duplicating the financial transaction.
- Manual receipts and expenses must use the same ledger. A payer display field may be useful for Money In, but confirm existing `receiver_name` semantics before adding/renaming fields.

#### `transaction_attachments`

- `id` uuid PK; `transaction_id` integer FK to `transactions_live.id`.
- File name and content type are text. The upload timestamp is recorded in `created_at`.
- Private Blob reference uses an opaque object key, content type and byte count. Business file delivery uses a private retry queue. The receipt worker registers newly delivered, owned receipt images as attachments when business file handling is enabled.

### 5.8 Business events (2)

#### `events`

- `id` uuid PK; `business_id` uuid FK.
- `client_id`, `project_id` uuid FK nullable; `created_by` uuid FK to user_profiles nullable.
- `title`, `description`, `event_type` text; `event_date` timestamptz; `created_at` timestamptz.

Examples: site visit, material delivery, contractor work started/completed, advance request, client meeting, reassignment, project delay. Record actual operational events, not inferred activity from payment records.

#### `event_participants`

- `id` uuid PK; `event_id` uuid FK; `workforce_id` uuid FK.
- `participation_role` text.
- Unique `(event_id, workforce_id)`.

### 5.9 Reminders (1)

#### `reminders`

- `id` uuid PK; `business_id` uuid FK.
- `client_id`, `project_id`, `workforce_id` uuid FK nullable.
- `assigned_to`, `created_by` uuid FK to user_profiles (assigned_to nullable).
- `title`, `description`, `priority`, `status` text.
- `due_date`, `completed_at`, `created_at` timestamptz (completed_at nullable).

### 5.10 Documents (1)

#### `documents`

- `id` uuid PK; `business_id` uuid FK.
- `client_id`, `project_id` uuid FK nullable; `uploaded_by` uuid FK to user_profiles.
- `file_name`, `document_type` text; `created_at` timestamptz.
- Private Blob object key, content type and byte count. Authenticated FastAPI download enforces business membership. File bytes and deletion requests are durably queued.

Document types include quotations, invoices, agreements, drawings, project photographs and supporting documents. Dedicated quotation/invoice tables are deferred.

### 5.11 Audit logging (1)

#### `audit_logs`

| Column | Type | Purpose |
|---|---|---|
| id | uuid PK | Audit entry identifier |
| business_id | uuid FK nullable | Business, when applicable |
| table_name | text | Affected table, preferably schema-qualified |
| record_id | text | Affected PK as text, supports UUID and integer keys |
| operation | text | INSERT, UPDATE, DELETE |
| old_values | jsonb nullable | Previous row snapshot |
| new_values | jsonb nullable | Updated row snapshot |
| changed_columns | text[] | Changed field names |
| changed_by | uuid nullable | Actor user ID, where known |
| change_source | text | manual, ingestion, laya, api, system, migration, etc. |
| changed_at | timestamptz | Change time |
| metadata | jsonb nullable | Request correlation, actor metadata, etc. |

**Important correction to earlier diagrams:** `record_id` cannot be UUID-only because `transactions_live.id` is integer. Use text (or a structured PK representation if composite keys are introduced). It must not be a FK to a specific entity. Preserve audit records after target deletion. Decide actor/business FK retention semantics so deletion cannot erase or block required audit history.

Implement reusable PostgreSQL row triggers for INSERT/UPDATE/DELETE across audited tables, excluding audit_logs itself. Record old/new snapshots atomically with the original change, skip no-op updates where appropriate, and avoid recursive trigger writes. Restrict reads and make logs append-only to normal app users; database administrators are not inherently prevented from changing them. Redact secrets and unnecessary sensitive values. Identify actors through trusted authentication/request context; do not trust actor IDs sent directly by clients. Direct SQL may have no app user identity and must be recorded accordingly. Audit history starts when triggers are installed; past changes cannot be reconstructed reliably.

### 5.12 Agent questions (1)

`ai_clarifications` records the business, agent, entity type, entity ID, field, original value, question, context, suggestion, confidence, priority, assignee and resolution. Entity IDs use text to represent both integer ledger keys and UUID directory keys. Assignees and resolvers reference memberships in the same business. A partial unique index allows one pending question per entity field. The API registry defines writable targets and validates against each domain's schema and constraints. The API rejects stale answers. Owners and admins can dismiss obsolete questions, and accepted answers record actor, value and time in the same transaction as the target update. A private job queue reconciles missing ledger context after commit.

## 6. Relationship diagram

See the [data architecture diagrams](docs/data-architecture/README.md) for an ERD of the locally reproduced migration schema and a separate full target ERD with editable Mermaid sources.

```mermaid
erDiagram
    BUSINESSES ||--o{ BUSINESS_MEMBERS : has
    USER_PROFILES ||--o{ BUSINESS_MEMBERS : joins
    BUSINESSES ||--o{ CLIENTS : manages
    CLIENTS ||--o{ CLIENT_CONTACTS : has
    CLIENTS ||--o{ CLIENT_ALIASES : known_as
    BUSINESSES ||--o{ PROJECTS : owns
    CLIENTS ||--o{ PROJECTS : commissions
    PROJECTS ||--o{ PROJECT_ALIASES : known_as
    PROJECTS ||--o{ PROJECT_MILESTONES : contains
    BUSINESSES ||--o{ WORKFORCE : maintains
    WORKFORCE ||--o| EMPLOYEE_DETAILS : employee_profile
    WORKFORCE ||--o| CONTRACTOR_DETAILS : contractor_profile
    WORKFORCE ||--o{ WORKFORCE_ALIASES : known_as
    PROJECTS ||--o{ PROJECT_ASSIGNMENTS : has
    WORKFORCE ||--o{ PROJECT_ASSIGNMENTS : assigned_to
    PROJECTS ||--o{ CONTRACTOR_ENGAGEMENTS : has
    WORKFORCE ||--o{ CONTRACTOR_ENGAGEMENTS : undertakes
    WORKFORCE ||--o{ WORKFORCE_ATTENDANCE : attends
    PROJECTS o|--o{ WORKFORCE_ATTENDANCE : site
    BUSINESSES ||--o{ WORKFORCE_ATTENDANCE : records
    USER_PROFILES o|--o{ WORKFORCE_ATTENDANCE : recorded_by
    BUSINESSES ||--o{ VENDORS : maintains
    VENDORS ||--o{ VENDOR_ALIASES : known_as
    BUSINESSES ||--o{ TRANSACTION_CATEGORIES : defines
    BUSINESSES ||--o{ TRANSACTIONS_LIVE : records
    TRANSACTION_CATEGORIES o|--o{ TRANSACTIONS_LIVE : categorizes
    CLIENTS o|--o{ TRANSACTIONS_LIVE : associated_with
    PROJECTS o|--o{ TRANSACTIONS_LIVE : associated_with
    WORKFORCE o|--o{ TRANSACTIONS_LIVE : associated_with
    VENDORS o|--o{ TRANSACTIONS_LIVE : associated_with
    USER_PROFILES o|--o{ TRANSACTIONS_LIVE : created_by
    USER_PROFILES o|--o{ TRANSACTIONS_LIVE : verified_by
    TRANSACTIONS_LIVE ||--o{ TRANSACTION_ATTACHMENTS : has
    BUSINESSES ||--o{ EVENTS : records
    CLIENTS o|--o{ EVENTS : related_to
    PROJECTS o|--o{ EVENTS : related_to
    USER_PROFILES o|--o{ EVENTS : created_by
    EVENTS ||--o{ EVENT_PARTICIPANTS : includes
    WORKFORCE ||--o{ EVENT_PARTICIPANTS : participates
    BUSINESSES ||--o{ REMINDERS : tracks
    CLIENTS o|--o{ REMINDERS : related_to
    PROJECTS o|--o{ REMINDERS : related_to
    WORKFORCE o|--o{ REMINDERS : related_to
    USER_PROFILES o|--o{ REMINDERS : assigned_to
    USER_PROFILES o|--o{ REMINDERS : created_by
    BUSINESSES ||--o{ DOCUMENTS : stores
    CLIENTS o|--o{ DOCUMENTS : related_to
    PROJECTS o|--o{ DOCUMENTS : related_to
    USER_PROFILES o|--o{ DOCUMENTS : uploaded_by
    BUSINESSES ||--o{ AI_CLARIFICATIONS : owns
    BUSINESS_MEMBERS o|--o{ AI_CLARIFICATIONS : assigned_to
    BUSINESS_MEMBERS o|--o{ AI_CLARIFICATIONS : resolved_by
    BUSINESSES o|--o{ AUDIT_LOGS : scoped_to
```

The ERD represents the intended steady-state model. During migration, legacy rows may temporarily lack business ownership and other mandatory context. Subtype exclusivity, same-business constraints and polymorphic audit targets require additional enforcement beyond ERD cardinalities.

## 7. Transaction message protocol

### Existing messages

Previous inspections revealed informal combinations of project codes, locations, worker names and payment purposes. Synthetic examples include `plaster worker-a demo-01`, `electrical demo-02` and `worker-b fuel`.

### Proposed format for new entries

```text
c:client, p:project, w:worker, v:vendor, r:reason
```

- `c` = client name or alias.
- `p` = project code, project alias or locality.
- `w` = employee/contractor name or alias.
- `v` = vendor name or alias.
- `r` = reason or purpose of payment.

Fields can appear in any order; omit unknown or irrelevant fields. Keep original unstructured messages supported. Amount/date/reference are already captured by the existing receipt workflow; do not require retyping them. Example inputs (illustrative, not verified mappings):

```text
p:demo-01, w:worker-a, r:plaster advance
c:client-a, p:demo-02, r:hardware
w:worker-b, r:fuel
p:demo-03, v:hardware shop, r:laminate
r:shop rent
```

Use a deterministic parser for labelled fields, normalization and exact code/alias matching. For older messages, use token matching, validated vocabulary and Laya where appropriate. Confirm that the owner finds this syntax practical; Apple Shortcuts selectable fields are an alternative to forcing typed labels. Treat messages as untrusted data, not executable instructions.

### Alias matching rules

- Support case-insensitive normalization, punctuation/whitespace normalization and verified spelling variants.
- Keep canonical names and aliases separate; unique alias per parent is reasonable, but aliases may legitimately match multiple entities.
- A locality is not a globally unique project identifier. Resolve it using client/project/assignment context.
- Do not auto-merge near matches or trust unverified aliases. Require owner confirmation to register new aliases.
- Search canonical names, project codes and aliases in both frontend selectors and backend matching.

## 8. Transaction context completeness

Owners and admins configure categories per business, including direction and four required-entity flags. Category creation is explicit. The matrix below gives possible examples. Split payments remain deferred.

Not every transaction needs all four entity links. Define rules through `transaction_categories`; these are proposed defaults to verify with the owner:

| Category | Project | Client | Workforce | Vendor |
|---|---|---|---|---|
| Project contractor payment | Required | Derived from project | Required | Not required |
| Site material purchase | Required | Derived | Not required | Required |
| Employee salary | Not required | Not required | Required | Not required |
| Client project payment | Required | Derived | Not required | Not required |
| Worker fuel allowance | Optional | Derived if project known | Required | Not required |
| Site transport | Required | Derived | Optional | Optional |
| Shop rent/general overhead | Not required | Not required | Not required | Optional |

`context_status` values:

- `pending`: newly captured, not yet classified or missing message.
- `processing`: classification in progress; must recover after timeout/crash.
- `partial`: some applicable context is validated but required fields remain missing.
- `needs_review`: ambiguous, conflicting or low-confidence context needs human input.
- `complete`: required category/direction and applicable entity links validated.
- `failed`: technical error; transaction still saved and eligible for retry/review.

The database validates category direction, derives the project client, and recomputes completeness on ledger writes and changes to category requirements. Manual review operates on the integer ledger row. With the question worker enabled, missing category and required links create pending questions after commit. Supplying the project also satisfies the client requirement. Unowned legacy rows stay outside business queries until a verified ownership backfill.

## 9. Laya integration — current AI scope

Laya is a local decision model, not a generative LLM. The existing low-resource Lubuntu server should primarily perform inference; Python orchestration remains in FastAPI. Do not assume the server's exact API schema, checkpoint version, supported token budget or confidence calibration without testing it.

### BusinessContextBuilder

Retrieve the following from PostgreSQL for Laya:

- Active clients and verified aliases.
- Active projects, project codes, names, area/city, client relationships and verified aliases.
- Active employees and contractors, names, aliases and specializations; honor parent/subtype statuses.
- Active vendors and verified aliases/categories (recommended for vendor matching).
- Relevant project-employee and project-contractor assignments and contractor engagement scopes.
- Business events from the last 10 days, including linked project/client and participants.
- Recent workforce attendance (recommended last 10 days).
- Transaction categories and meanings/required-field rules.

Build a compact transaction-specific payload rather than indiscriminately sending the full database. Cache relatively static context and invalidate when relevant business records change; refresh temporal context periodically. Preserve relevant candidates even if an alias lookup fails. For historical transactions, use the transaction date as the temporal anchor, include historically relevant inactive entities/assignments and avoid future events. Current statuses alone do not reconstruct historical activity; mark uncertainty when historical records are unavailable.

### Processing workflow

```mermaid
flowchart TD
    A[Save transaction in transactions_live] --> B{Message exists?}
    B -->|No| R[Pending context / manual review]
    B -->|Yes| C[Parse labelled or legacy message]
    C --> D[Resolve exact project codes and verified aliases]
    D --> E{Required fields confidently resolved?}
    E -->|Yes| V[Validate relationships and category rules]
    E -->|No| F[Build relevant business context]
    F --> G[Call local Laya]
    G --> H{Per-field confidence above 90 percent?}
    H -->|Yes| V
    H -->|No| R
    G -->|Unavailable or error| T[Retry or failed status]
    T --> R
    V --> I[Persist valid context without overwriting verified values]
    I --> J{Required context complete?}
    J -->|Yes| K[Mark complete]
    J -->|No| R
    R --> M[Angular Needs Context workspace]
    M --> N[Owner confirms or corrects]
    N --> V
    I --> AU[Automatic audit log]
```

Accept only valid model results with confidence strictly greater than 0.90 for each unresolved field. Scores at or below 0.90, unknown results, ambiguous aliases, or contradictory predictions require review. An exact verified deterministic match may be resolved without Laya. Never equate model confidence with measured accuracy; evaluate on human-confirmed historical examples before enabling automatic writes.

### Laya request example (illustrative contract, validate against deployed server)

```json
{
  "state": "Transaction message: worker-a advance. Worker A started plaster work at Demo 01 yesterday and finished work at Demo 02 recently.",
  "questions": {
    "project": {
      "type": "choice",
      "instructions": "Select the project supported by the transaction message and verified business context. If uncertain, select unknown.",
      "criteria": {
        "P001": "Demo 02: recently completed plaster work",
        "P002": "Demo 01: recently started plaster work",
        "not_applicable": "Non-project payment",
        "unknown": "Insufficient information"
      }
    }
  }
}
```

The IDs and context above are examples, not verified business data. In production, generate candidates from database records; validate returned IDs against the allowed candidate set and business ownership. Derive the client from the project when applicable. Unknown and not-applicable are distinct outcomes; not-applicable must agree with category rules.

### Deployment and operational constraints

- One loaded Laya instance and sequential inference initially; benchmark actual memory, latency and context size on the 6 GB laptop.
- Prefer a private authenticated connection or an outbound polling worker on the laptop, rather than public unauthenticated inference access or router port forwarding.
- Implement bounded timeouts, retries/backoff, job recovery, idempotency and concurrency protection. A failed classification must never roll back an already saved financial transaction.
- Do not transmit unnecessary bank information or private data to the model.
- The dashboard may show actual model connectivity and measured results, but must not fabricate model metrics or accuracy.

## 10. Angular frontend scope

The Angular frontend lives in the sibling directory `D:\frontend` and has its own private GitHub repository, [MG-OS-FRONTEND](https://github.com/AshruthKadira/MG-OS-FRONTEND). The first implementation ports the nine supplied Stitch screens into routed feature components with a shared screen component and locally compiled design tokens. Preview data and actions are local to the browser. Live configuration uses Supabase sign-in and a bearer-token API client. Live operations depend on the backend's JWT validation, authorization and business endpoints.

Live sign-in opens the Home Dashboard with the Stitch workspace navigation and business-scoped metrics, cash flow chart, active projects and activity for the current India business day. The dashboard reports 30-day financial totals and excludes transactions whose direction is unknown. Pending reminders and clarification counts come from the business records. The selected business carries across live routes during the session. Projects use cards and support maps, locality, codes, aliases, milestones and independent stage/status. Workforce includes type-specific profiles, aliases, assignments, agreements and attendance. Cash Flow manages categories and the ledger. Needs Context exposes incomplete entries, pending agent questions and answered history. Business Activity includes an event timeline, participants, reminders, files and audit history. Runtime configuration can also load the original design preview with example data.

Desktop-first, mobile-friendly operations application. Use simple UI for the owner, searchable selectors and verified aliases. Maintain an operational home dashboard rather than replicating Power BI.

The live operations and directory screens use a shared Material Symbols directive for labeled actions, search and filters, the project map link, and ledger direction and review states. Icons supplement the visible labels and are hidden from assistive technology. Transaction arrows follow the Home Dashboard convention, and the context badges distinguish pending, partial and complete records.

The signed-in workspace provides quiet browser-generated feedback for navigation and tab switches and for icon actions. Sound starts on user interaction, and the header toggle persists the preference in the current browser. Disabled controls and reselecting the active tab are silent.

| Module | Core functionality |
|---|---|
| Login and settings | Supabase Auth, role-aware navigation, secure session handling |
| Home | Today's cash flow, active clients/projects/workforce, outstanding attention items, recent events |
| Cash Flow | All transactions, Money In, Money Out, manual entries, filters and transaction details |
| Needs Context | Pending/partial/needs_review/failed transactions, missing applicable fields, original message, model confidence where available, confirm/save/reclassify |
| Clients | Active/past directory, contact details, aliases, projects and transaction history |
| Projects | Active/inactive and stage filters, code, address/area/city/Maps URL, milestones, assignments, engagements, documents and basic financial summaries |
| Workforce | Employees and contractors, aliases, active/inactive states, profiles and assignments |
| Attendance | Daily and historical attendance, site sessions and worked hours |
| Vendors | Supplier directory, aliases and related payment history |
| Events | Daily operational timeline and participants |
| Reminders | Upcoming/overdue tasks and linked entities |
| Documents | Authorized upload/download/preview and metadata |
| Audit Logs | Read-only change history with before/after comparison |
| Laya Intelligence | Model connectivity, context inspection, test classification without writes, measured processing status |

Needs Context should allow users to resolve fields independently, save partial context, show canonical entities, derive the client from a selected project, and review the next transaction quickly. Highlight required fields according to category, not every NULL. Keep historical backlog separate from the daily review queue.

## 11. FastAPI development approach

The owner approved the following feature-first target layout. Preserve `azure_app:app` as the deployment entry point when introducing the application package.

```text
repo-root/
  azure_app.py            # Azure ASGI entry point
  app/
    main.py               # assemble routers and worker lifespan
    core/                 # config.py, db.py, auth.py (FastAPI dependencies)
    modules/
      transactions/       # router, schemas, service, repository, receipt parser, image worker
      users/              # application profiles
      businesses/         # memberships and role authorization
      classification/     # context building, parsing and alias resolution
      voice/              # voice workflows and user confirmation
                          # add other business modules as each workflow ships
    integrations/         # azure_ocr.py, azure_blob.py, supabase_auth.py, laya.py
      voice/              # provider-specific voice clients
  supabase/migrations/
  tests/                  # group tests by business feature
```

Keep existing OCR/ingestion endpoints compatible. Add new versioned APIs for business CRUD, aliases, assignments, engagements, transaction filtering/context review, categories, events, attendance, documents and audit. Suggested future endpoints (not existing guarantees):

- `GET /health` and a readiness check with appropriate information exposure.
- `GET /transactions` and `GET /transactions/incomplete`.
- `PATCH /transactions/{id}/context` for validated context updates.
- `POST /transactions/{id}/classify` to enqueue/retry classification.
- `POST /classification/test` for dry-run model testing.
- `GET /context/business` and transaction-specific context endpoints restricted to appropriate backend/admin users.

Use FastAPI OpenAPI as the contract for Angular; consider generating typed TypeScript clients. Enforce authorization on the backend for every resource. Do not treat Angular guards as a security boundary.

The authenticated API is scoped under `/api/v1/businesses/{business_id}`. See OpenAPI for the dashboard, directory, attendance, assignment, profile, category, event, participant, reminder, ledger, file and clarification routes. `GET /dashboard` returns live metrics, chart buckets, active project summaries and today's events for the selected business. `PATCH /transactions/{integer_id}` updates only context. Web users and future agents submit answers to `POST /clarifications/{id}/resolve`. Audit history is read-only. Every operation verifies active membership within its database transaction.

## 12. Environments, security and deployment

| Component | Development | Test/staging | Production |
|---|---|---|---|
| Angular | localhost | Test website | Live website |
| FastAPI | local | Separate Azure test app or suitable isolated equivalent | Existing Azure app |
| PostgreSQL | Local or isolated test DB | Separate Supabase test project/DB | Existing Supabase production |
| File storage | Local/mock | Separate test container/bucket | Private production storage |
| Auth | Test users | Test users | Actual business users |
| Laya | Test requests | Isolated test jobs | Production jobs, no test credentials |

Never use production database credentials in test environments. Use synthetic or sanitized test data. Confirm Azure/Supabase plan limits and costs before provisioning; exact hosting products and deployment strategy are still undecided.

The repository supports receipt inserts into `transactions_dev` through `TRANSACTIONS_TABLE` in an isolated development database. The production default is `transactions_live`. A local FastAPI instance and isolated PostgreSQL database were started for the first Shortcuts test. Receipt upload validation and hosted development deployment are pending.

The backend README lists the development settings for the ignored `.env`. Angular deployments on a separate origin require explicit `CORS_ALLOWED_ORIGINS`. `GET /health` reports liveness and `GET /ready` runs a read-only database connectivity check.

The local integration launcher in [dev/local](dev/local/README.md) uses a separate Supabase PostgreSQL instance, local Auth, Azurite, and a synthetic OCR service. It serves live Angular and FastAPI together at http://127.0.0.1:8010. The generated development environment selects local `public.transactions_live` so the full migration set and application ledger work together.

Running `serve` again reports an existing ready local app. If another process occupies port 8010 or 8011, the launcher reports the conflict before building Angular.

For a PowerShell foreground session with the development settings in `.env`, run `python -m uvicorn azure_app:app --host 127.0.0.1 --port 8000` from the repository root. Substitute the current Wi-Fi address for `127.0.0.1` when testing from an iPhone. Direct execution of `.local-dev/run.py` requires the repository root on Python's import path and redirects output to `.local-dev/api.log`.

FastAPI requires a PostgreSQL connection string through `DATABASE_URL`. The connection requires TLS by default and uses a ten-second connection timeout. The local integration environment can explicitly disable TLS for a numeric loopback address. The receipt-only local setup can select `public.transactions_dev`. Read-only inspection found that the existing Supabase dev table shares a project with the production ledger. Use an isolated dev database by default. A shared-project connection requires an explicit decision and a login restricted to the dev table.

Percent-encode reserved characters in the password portion of `DATABASE_URL`, including `@` as `%40`. Keep the `@` before the hostname as the delimiter and require TLS for hosted development connections.

Set `TRANSACTIONS_TABLE=public.transactions_live` in the production Azure App Service environment. The setting selects the insert table within the already configured database. The production database connection must reach the database containing that table, and its role must be able to insert into it.

Hosted status observed on 2026-12-15. The `mahendra-os` frontend App Service had a successful GitHub deployment and returned Azure's `403 Site Disabled` even after the owner reported starting it. Inspect **Properties → Site status** for Azure's reason and check the App Service plan quotas and subscription state if the site remains disabled. For Linux Node App Service, serve the Angular build under `dist/mahendra/browser` with SPA fallback. The checked-in `npm start` launches Angular's development server.

The public `mg-backend` OpenAPI document lists `/api/v1/me`, and the route returns HTTP 401 without a token. A subsequent browser preflight returned HTTP 200 with the exact Cloud Run origin allowed. All ten schema migrations are recorded in production Supabase. The initial business and active admin membership have been provisioned. End-to-end sign-in remains to be verified with the account holder.

Use [the Supabase migration runbook](supabase/README.md) to preview and apply architecture migrations. The wrapper targets the explicit project ref, previews by default, and uses Supabase migration history. Production now has 27 public application tables and 32 columns on the existing integer-ID ledger. Verification of receipt ingestion and signed-in membership through the production API remains pending.

The [Angular frontend](https://mahendra-frontend-157911142987.asia-south1.run.app) runs on Google Cloud Run in Mumbai (`asia-south1`) in project `mahendra-os-frontend-ff90ba`. It uses request-based billing, zero minimum instances and a maximum of two. The image deployed initially as revision `mahendra-frontend-00002-hdx` reads `FRONTEND_PREVIEW`, `API_BASE`, `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` at container startup and generates the uncached browser settings from them. The public config now reports live mode with API and Auth settings present. Local Angular commands can also read `.env.local`.

The Angular repository's `main` branch contains the GitHub Actions pipeline. Pull requests targeting `main` run the build and browser tests. Updates to `main` run the same checks, then build and smoke-test an image, push it to Artifact Registry, and update the Cloud Run service by digest. The Cloud Run service remains the source of runtime settings. Google Cloud Workload Identity Federation is provisioned for the exact repository, workflow and `main` ref. The first successful automatic release was run `49739940694`, after a bounded retry was added to the container startup probe.

For integrated operations, use `public.transactions_live` inside an isolated database. Set `RECEIPT_BUSINESS_ID` to an explicitly provisioned business to assign new receipts. Enable `LEDGER_QUESTIONS_ENABLED=true` to process the private missing-context queue, and enable business files only after provisioning private Blob access. Older, unowned records require a separately reviewed ownership backfill.

Suggested environment configuration names (adapt to current code rather than rename working secrets blindly):

```dotenv
APP_ENV=
DATABASE_URL=
SUPABASE_URL=
SUPABASE_PUBLISHABLE_KEY=
SUPABASE_SERVICE_ROLE_KEY=
AZURE_VISION_ENDPOINT=
AZURE_VISION_KEY=
LAYA_SERVER_URL=
LAYA_API_KEY=
LAYA_CONFIDENCE_THRESHOLD=0.90
STORAGE_PROVIDER=
STORAGE_CONTAINER=
CORS_ALLOWED_ORIGINS=
LOG_LEVEL=
```

No real keys, passwords, connection strings or private model server URLs belong in this context file or Git. Service-role credentials, if actually needed, are backend-only. Use separate least-privilege database/application credentials and Azure app settings or a secret manager. Angular may only receive public configuration and appropriate publishable auth keys.

### Database and API security requirements

- Inspect current grants/RLS and how the ingestion endpoint authenticates before making policy changes.
- Enable appropriate RLS on exposed tables and apply business-membership policies. Backend access via privileged roles must separately enforce authorization; service-role and database owner access may bypass RLS.
- Enforce business isolation in API queries and cross-entity references, including child records, aliases and attachments.
- Test unauthenticated access, cross-business access, role restrictions, audit immutability and private file access.
- Validate Supabase user tokens server-side and use trusted membership/role records.
- Proposed JWT flow for the Angular application: Supabase Auth issues and refreshes user access tokens. Angular sends the access token as a bearer token. FastAPI dependencies in `app/core/auth.py` use a verifier in `app/integrations/supabase_auth.py` and check active business membership and permissions before querying business data. The existing Shortcut uses its ingestion API key.
- `SUPABASE_URL` selects the trusted project issuer. FastAPI validates asymmetric ES256 or RS256 signatures against the issuer's JWKS and requires the authenticated audience. `GET /api/v1/me` resolves active membership roles from PostgreSQL. Legacy shared-secret signing projects require a signing-key migration before using this path.
- Review database functions, views, triggers, grants and migrations for least privilege. Restrict audit access and avoid exposing privileged functions to public API roles.
- Use backups with tested restore, TLS, explicit CORS origins, input validation and log redaction.
- Maintain regression tests and controlled CI/CD; deploy only after passing test environment checks.

## 13. File storage decision

New receipts go to Azure Blob Storage account `mgstorageaccount`, container `transactions`, after PostgreSQL commits the transaction. Enable archiving through `RECEIPT_BLOB_ACCOUNT` after applying the ledger-specific migration. Use separate storage for development.

`POST /extract-receipt` keeps the Shortcut contract of an `x-api-key` header and a raw image or multipart upload in the `image` or `file` field. HTTP 200 returns exactly `message`, `data`, and `confidence`, including when Blob archiving is enabled. When enabled, the route commits the ledger row and temporarily queues the original bytes in a private PostgreSQL schema. The background worker sees only committed rows. It retries Blob delivery with backoff across app restarts and clears the queued bytes after confirmation. Identical image bytes acknowledge the existing receipt without returning its stored data or assigning it to a different business. Different images of one payment still require a business deduplication rule. The queue is operational infrastructure, outside the 27 application entities.

Business documents and transaction attachments share the configured private Blob container, with unique business-scoped object keys. `BUSINESS_FILES_ENABLED=true` enables their upload/delivery after migration. Original archived receipt attachments are retained with the ledger entry. Hosted access and backup restore require staging verification.

The backend should authorize file operations, store binaries in private object storage, and store durable object keys and metadata in PostgreSQL. Generate short-lived authorized access URLs when needed. Never store expiring access URLs as permanent references. Add validation for file size, content type, safe names and access permissions. Decide cleanup/recovery for partially completed uploads and deleted files.

Suggested storage key layout:

```text
businesses/{business_id}/projects/{project_id}/photographs/...
businesses/{business_id}/projects/{project_id}/agreements/...
businesses/{business_id}/clients/{client_id}/documents/...
businesses/{business_id}/transactions/{transaction_id}/receipts/...
```

Use a provider-neutral storage interface in FastAPI so changing provider does not require rewriting business modules. Do not automatically migrate any existing files or create public containers.

## 14. Implementation priorities and exit criteria

| Priority | Milestone | Exit criterion |
|---|---|---|
| P0 | Existing workflow validation | Azure API, receipt OCR, Apple Shortcuts and PostgreSQL insert verified end-to-end; baseline request/response contracts and regression tests documented |
| P0 | Production safety | Existing schema/dependencies inspected, backup created and restore tested, legacy table and RLS risks reviewed |
| P0 | Isolated environments | Local/test FastAPI and separate test DB configured; sanitized seed data; no test writes to production |
| P1 | Schema and migrations | 26-table target migrations tested in dependency order; transactions_live preserved; constraints, audit triggers, indexes and RLS verified |
| P1 | Backend foundation | Auth, authorization, modular FastAPI structure and core business REST APIs implemented |
| P1 | Angular foundation | Login, application shell, API client, business directory modules working end-to-end |
| P1 | Financial operations | Cash Flow, manual entries and Needs Context review working without Laya |
| P2 | Daily operations and storage | Assignments, engagements, attendance, events, reminders, documents and audit UI working; file provider selected |
| P2 | Laya integration | Context builder, parsing, alias resolution, async classification, retry and review tested on actual local hardware |
| P3 | Release | End-to-end regression, access isolation, failure recovery, migration rehearsal and production rollout plan validated |
| P3 | Business onboarding | Owner questionnaire completed; verified master data and current relationships populated |
| P3 | Historical enrichment | Historical transactions classified progressively and reviewed; daily workflow established |

### Migration dependency order

1. Foundation: businesses, user_profiles, business_members.
2. Clients and contacts/aliases; projects and milestones/aliases.
3. Workforce, employee_details, contractor_details, workforce_aliases.
4. Project assignments, contractor engagements, workforce attendance.
5. Vendors and vendor_aliases.
6. Add configurable categories and extend transactions_live in place. Queue missing-context questions after commit. Add transaction attachments. Split-payment allocations remain deferred.
7. Events, event participants, reminders, documents.
8. Audit logging, constraints, indexes, RLS and grants as part of the migrations before application access is enabled.

Create version-controlled migrations; do not apply ad hoc schema changes directly to production. Security and audit design should be established early and tested throughout, not postponed until UI implementation. Backfill `business_id` and other validated legacy fields in controlled steps. Review row counts and data invariants before and after migration.

## 15. Business onboarding after the operational MVP

Once the website, test environment and production release are ready, use existing database evidence to prepare a business discovery report before interviewing the owner. Verify candidates with him rather than asking him to recall everything from scratch.

1. Confirm current and relevant past clients, canonical names and aliases.
2. Confirm projects, codes, locations/Maps URLs, stages, status and client relationships.
3. Identify full-time employees, individual contractors, vendors and their verified aliases/specializations.
4. Populate actual project assignments and contractor engagements, including agreed amounts and dates.
5. Define transaction categories, required fields and the owner's business vocabulary.
6. Reconcile project values, recorded payments, outstanding dues and missing cash/historical transactions without double counting.
7. Record significant business events from the last 10 days and verified attendance/site assignments.
8. Validate the message protocol and Laya classification against human-confirmed examples.
9. Train the owner to use the website and review incomplete daily transactions.

### Candidate evidence already identified (unverified)

- Historical messages contain candidate project identifiers, possible links to localities, workforce names with spelling variants, and terms for advances, balances, fuel, labor and materials. Review the original evidence in private onboarding materials.

A historical mention of a person does not establish employment status, a site assignment, attendance or whether a payment was contractual. Do not seed inferred identities as verified production records. Prefer a separate discovery worksheet/report rather than committing real financial details or personal contact information to the repository.

## 16. Future plans — explicitly outside current scope

### Voice agents

Voice agent integration is planned. The daily standup below is a proposed use case.

The eventual evening standup should retrieve that day's incomplete transactions plus relevant unresolved items. Ask only for missing or uncertain business context. The owner will commonly use client aliases, project locations and workforce/vendor nicknames. Resolve these against the actual database and read back canonical client, project, workforce/vendor and payment purpose. Obtain explicit confirmation before persisting context through the same validated FastAPI APIs and audit triggers. Allow unknown or skipped responses and carry unresolved items forward. Later it may also capture attendance and significant business events.

The general clarification repository can serve a future voice client through the validated API. Conversational provider, speech, session management and retention policy remain open.

### Power BI

Connect Power BI to PostgreSQL through a dedicated read-only reporting role and controlled reporting views. Planned deep analysis: cash flow trends, project profitability, expense categories, contractor dues, workforce utilization, vendor concentration, client/geographical growth and classification performance. Separate cash flow from actual accounting profit; reliable profitability requires complete cost/revenue allocation, historical reconciliation and handling of shared costs.

### Sellbird outreach evaluation

A proposed standalone trial would use Sellbird to identify residential architecture or design firms in one service area and review candidates for installation partnerships. Keep early prospects in Sellbird. If a prospect becomes a client, the owner can use the existing client form and record Sellbird as the source. Local coverage and contact quality still need a field trial. Sellbird documents mailbox setup in its own dashboard under Set up > Inboxes > Add inbox. Provider credentials belong in the standalone Sellbird installation.

### Other possible enhancements

Quotations/invoices, payment schedules, procurement/material tracking, multi-entity transaction allocations, formal classification evaluation/history, inventory and advanced automation. These are deferred; do not create speculative tables or features unless requested and justified by confirmed business requirements.

## 17. Open decisions and known risks

- Existing Azure deployment and repository code have not yet been validated against the current workflow.
- Test environment hosting, cost, CI/CD and database migration tooling must be finalized after inspecting the actual repository and infrastructure.
- Current production RLS/grants and historical database quality must be rechecked. Fix permissions safely without breaking Apple Shortcuts.
- Configure actual business category names, directions and required links during onboarding. The schema ships without seeded financial classifications.
- Verify existing receipt timestamp timezone, amount semantics, direction, payment identifiers, and original OCR confidence usage.
- Split payments and allocation rules are deferred.
- Define the authoritative status/provenance strategy for partially human-verified fields and reliable async job retry behavior before automatic writes.
- Verify hosted staging delivery with managed identity and a private container for receipts and business files. Decide how to reconcile older blobs and legacy ownership before backfill.
- Verify Laya's actual request/response format, supported context size, model version, latency, private connectivity and empirical classification precision before production automation.
- The 90% threshold is a proposed acceptance policy, not proven accuracy. Evaluate against verified examples.
- Exact SQL migration scripts, API contracts and RLS policies are not delivered by this context document; implement and test them separately.

## 18. Instructions for developers and coding assistants

The mandatory read-before-work and update-before-completion workflow in Section 0 applies to every item below.

- Read existing source code, configuration examples and tests before assuming a file layout or API contract.
- Start with a read-only assessment and regression tests for the existing workflow. Do not rewrite the working ingestion stack simply to match a proposed folder structure.
- Implement in small, testable vertical slices (DB migration -> backend API -> Angular UI), retaining compatibility.
- Use the 26-table design as a target, not proof of deployed tables. Inspect the database before generating migrations.
- Do not execute production migrations, deletes, renames, credential rotations or destructive operations without explicit authorization.
- Preserve raw financial evidence and original transaction messages. Never fabricate identities, financial totals, model results or current infrastructure state.
- When requirements conflict with this document, prefer the owner's latest explicit decision, identify the conflict and update this context after confirmation.
- Keep scope practical: operational website first, deterministic resolution and Laya second, deep analytics and conversational automation later.


## 19. Decision and Change Log

Maintain this section in chronological order, appending new entries at the end. Preserve historical entries; if a decision changes, append a superseding entry and update the relevant architectural section. Do not silently rewrite history. This is the engineering change log, separate from the application's PostgreSQL `audit_logs` table, which tracks business-record changes.

### Entry template

Copy this template for each task or coherent set of changes. Use `None` or `Not applicable` where appropriate.

```markdown
### YYYY-MM-DD — Short task or decision title

- **Status:** Proposed / Approved / In progress / Implemented / Verified / Blocked / Deferred / Rejected / Rolled back
- **Environment:** Documentation / Local / Test / Production
- **Owner or actor:** Developer, coding assistant, or business owner (as appropriate)
- **Decision(s):** What was decided; note any superseded decisions.
- **Reason:** Why the decision or change was necessary; relevant alternatives/trade-offs.
- **Changes:** Each affected file or module and a concise description of the change.
- **Database/API impact:** Schema, migration identifiers, endpoint changes, data impact, compatibility and security implications, or none.
- **Validation:** Actual tests/checks run and their results; list checks not run.
- **Deployment and recovery:** Deployment status, rollback/recovery considerations, or not applicable.
- **Open items / next steps:** Remaining work, blockers or follow-up decisions.
- **References:** Issue, PR or commit identifier if available; never invent one.
```

### 2026-12-05 — Establish mandatory repository context workflow

- **Status:** Approved documentation policy; repository adoption pending.
- **Environment:** Documentation only.
- **Owner or actor:** Business owner/developer and coding assistant.
- **Decision(s):** Reading the entire latest `context.md` before each task is mandatory. All material decisions and repository changes must be recorded in this document, and affected sections must remain current. A root-level `AGENTS.md` provides a discoverable entry point for coding assistants.
- **Reason:** Preserve architectural continuity, prevent repeated or conflicting decisions, make implementation history traceable and keep future development aligned with the business requirements.
- **Changes:** `context.md` — added Section 0 mandatory workflow, linked developer instructions to it, and added Section 19 with the change-log template and initial entry. `AGENTS.md` — created a companion instruction file requiring the workflow.
- **Database/API impact:** None; no schema migrations, API changes or production operations performed.
- **Validation:** Documentation checked for presence of the mandatory workflow and log sections; application tests not applicable.
- **Deployment and recovery:** Files prepared for placement in the existing backend repository; no Git commit, repository configuration or CI enforcement has been performed.
- **Open items / next steps:** Place both files in the repository root; merge the companion instructions into any existing `AGENTS.md` rather than overwriting unrelated rules. Begin P0 workflow validation. Consider a pull-request check requiring context updates alongside implementation changes.
- **References:** Owner's instruction to make context reading and decision/change logging mandatory.

### 2026-12-05 ? Align development receipt routing with environment isolation

- **Status and scope:** Local repository configuration. Development uses a separate database and credentials to protect the production ledger.
- **Files:** `config.py` selects the table, `routes.py` quotes its identifier, and `.env.dev.example` configures the development table. `.github/workflows/azure-webapp-dev.yml` uses dedicated development deployment settings so missing settings cannot fall back to the repository's production names. `README.md` documents setup. Section 12 and this entry in `context.md` record the implementation.
- **Database and API impact:** The receipt request and response contract is preserved. No schema migration, database write or deployment was performed.
- **Validation and remaining work:** Reviewed local configuration and workflow references. Runtime ingestion is unverified. Configure the isolated database, table and development app, then exercise the receipt workflow with synthetic data.

### 2026-12-05 ? Start the local Shortcuts test environment

- **Status:** Local API and database running at handoff.
- **Changes:** `.gitignore` excludes `.local-dev/`, which holds the local PostgreSQL cluster, bootstrap script and development API key. Sections 12 and 19 of `context.md` record the setup.
- **Database and API impact:** Created `mg_dev` and `public.transactions_dev` in a separate loopback-only PostgreSQL instance on port 55432. Uvicorn listens on the PC's Wi-Fi address at port 8000 and uses a fresh API key and existing Azure OCR configuration. No production database or deployment changes.
- **Validation:** Authenticated local health request succeeded. Confirmed the API role has INSERT on the development table and the live table is absent from the local database. iPhone reachability and end-to-end OCR and insert remain pending the owner's Shortcuts test.

### 2026-12-05 ? Add PostgreSQL connection string support

- **Status:** Implemented in the working tree. Supabase connection and receipt upload pending.
- **Changes:** `config.py` passes `DATABASE_URL` through to psycopg2 as the DSN. Existing individual settings remain available when the URL is absent. `.env.dev.example` and `README.md` document the URL and dev table settings. Sections 12 and 19 of `context.md` record the decision.
- **Database and API impact:** No schema or endpoint changes. Read-only Supabase inspection confirmed that the dev and live tables share one project. No writes were performed.
- **Validation:** Checked configuration resolution using an example DSN and the individual settings fallback. A real connection was not attempted because no dev connection string is configured.

### 2026-12-11 — Start and verify the local development server

- **Status and reason:** Started the existing local PostgreSQL cluster and FastAPI server at the owner's request. Used the Wi-Fi binding configured for Shortcuts and explicitly selected the isolated local database.
- **Changes:** Updated the startup guidance in Section 12 and this log in `context.md`. No application implementation changes.
- **Database and API impact:** Started local processes only. No migrations, receipt writes, API contract changes or deployment.
- **Validation:** Authenticated `POST /` returned `APP IS LIVE`, and `GET /docs` returned HTTP 200. A read-only query using the API database role confirmed `public.transactions_dev` exists in `mg_dev`.
- **Remaining work:** End-to-end receipt OCR and upload from the iPhone remain unverified. No receipt was submitted during startup.

### 2026-12-11 — Diagnose receipt persistence destination

- **Status:** Investigated; no application code change.
- **Environment:** Local development.
- **Owner or actor:** Coding assistant.
- **Decision(s):** Keep the local launcher pointed at the isolated `mg_dev.public.transactions_dev` database until a development Supabase `DATABASE_URL` is explicitly configured. The health endpoint is not a persistence endpoint; receipt inserts use `POST /extract-receipt`.
- **Reason:** The active launcher sets local PostgreSQL connection settings and `TRANSACTIONS_TABLE=public.transactions_dev`. It does not contact Supabase. Logs showed successful `POST /extract-receipt` responses and local insert preparation, while no Supabase connection was configured.
- **Changes:** `context.md` — recorded the investigation and destination clarification. No application source or database changes.
- **Database/API impact:** No migrations, writes to Supabase or API contract changes. Existing local receipt requests may have inserted into the isolated development table.
- **Validation:** Inspected `context.md`, `.local-dev/run.py`, `config.py`, `db.py`, `routes.py`, `.env`, and `.local-dev/api.log`. Confirmed `POST /` is a health check, receipt logs returned HTTP 200, and the local database role is configured for `mg_dev`.
- **Deployment and recovery:** No deployment. No recovery action required; local development data remains isolated.
- **Open items / next steps:** Configure a development Supabase `DATABASE_URL` and matching `TRANSACTIONS_TABLE` in `.env`, restart the API, then submit a synthetic receipt and verify the target row in Supabase. Do not point local testing at `transactions_live` without explicit authorization.

### 2026-12-11 — Clarify active environment file

- **Status:** Verified; no application code change.
- **Environment:** Local development.
- **Owner or actor:** Coding assistant.
- **Decision(s):** Configure runtime values in the Git-ignored `.env` file. Treat `.env.dev.example` as a copy/template only; it is not loaded automatically.
- **Reason:** `config.py` loads `.env` and `.ENV`, while `.env.dev.example` is documentation for creating a local environment file.
- **Changes:** `context.md` — recorded the environment-file clarification. No credentials copied into repository documentation.
- **Database/API impact:** None. The API still uses its currently running local configuration until restarted after `.env` is updated.
- **Validation:** Re-read the complete `context.md` and inspected `config.py` and `.env.dev.example`.
- **Deployment and recovery:** No deployment or restart performed.
- **Open items / next steps:** Copy only approved development values into `.env`, restart the API, and verify a synthetic receipt in the intended Supabase development table.

### 2026-12-11 — Stop the existing local API process

- **Status:** Completed; no application code change.
- **Environment:** Local development.
- **Owner or actor:** Coding assistant at the owner's request.
- **Decision(s):** Terminate the existing FastAPI Python process listening on the local API port before handing back the startup command. Keep the local PostgreSQL service running.
- **Reason:** Reset the API process cleanly so it can be restarted after environment configuration changes.
- **Changes:** `context.md` — recorded the process operation. No source, schema or configuration changes.
- **Database/API impact:** FastAPI process PID 17460 was terminated. Port 8000 was verified free afterward. PostgreSQL was not stopped and no database writes were made.
- **Validation:** Confirmed the process existed, terminated it, confirmed it was gone, and checked that no listener remained on port 8000.
- **Deployment and recovery:** No deployment. Restart with `python .local-dev/run.py` from the repository root.
- **Open items / next steps:** Configure `.env` first if the API should use Supabase, then run the startup command and verify `/docs` and a synthetic receipt request.

### 2026-12-11 — Verify the PowerShell foreground startup command

- **Status and environment:** Verified locally. The launcher log showed that direct script execution failed to import `azure_app`, and `python3` resolved to a Microsoft Store alias. The installed `python` ran Uvicorn successfully from the repository root.
- **Changes:** Updated Section 12 and this log in `context.md` with the foreground command. No application or environment configuration edits.
- **Database and API impact:** No database connection, receipt submission, schema changes or deployment. The foreground command reads the API key and database settings from the repository's `.env` when the shell has no overrides.
- **Validation:** Ran the documented command on port 8000. `GET /docs` returned HTTP 200 and authenticated `POST /` returned `APP IS LIVE`. Stopped the test process afterward and confirmed port 8000 had no listener.
- **Remaining work:** Database connectivity and receipt persistence were outside this startup check.

### 2026-12-11 — Correct the Supabase database URI

- **Status and environment:** Fixed URI parsing in local configuration. The receipt requests failed during connection setup, before an insert could run.
- **Changes:** Encoded the reserved password delimiter and enabled TLS in the ignored `.env`. Replaced the database, OCR and API credentials in `.env.dev.example` with placeholders. Updated Section 12 and this log in `context.md`.
- **Database and API impact:** No application code, schema, API contract or database data changes. No OCR request or receipt replay was performed.
- **Validation:** Confirmed that FastAPI settings and psycopg2 parse the intended host and development table. DNS resolved the direct host over IPv6. A TCP check outside the sandbox reached the database port without authenticating.
- **Remaining work:** The configured login is the shared project's `postgres` administrator. Replace it with development-only credentials before an authenticated query or receipt retry. Rotate the credentials previously present in the example file. The foreground API process still needs to reload its environment after the scoped login is configured.

### 2026-12-11 — Confirm production receipt table selection

- **Status and scope:** Confirmed from the application and deployment configuration. Updated Section 12 and this log in `context.md`.
- **Validation:** Verified that `TRANSACTIONS_TABLE=public.transactions_live` resolves to the qualified ledger name and that `DATABASE_URL` independently supplies the connection. The configuration check used a placeholder URL and made no database connection.
- **Database and API impact:** No application changes, deployment, production settings changes or receipt writes. Live connection settings and grants were outside the check.

### 2026-12-11 — Prepare receipt CSV import for the live ledger

- **Status:** Prepared and verified on local PostgreSQL. Running the script in Supabase is pending the owner.
- **Changes:** Created a Git-ignored, one-time SQL Editor script under `.local-dev/` containing the supplied CSV rows. Recorded the decision and validation in `context.md`.
- **Decision and database impact:** The script stages the rows in a temporary table and inserts into `public.transactions_live` in one transaction. It skips existing payments with the same nonblank transaction number or UTR and lets the live ledger generate IDs. A bounded lock serializes the duplicate check and insert with other writes. No application changes, schema migration or production writes were performed.
- **Validation:** Confirmed the target columns and identity through read-only Supabase metadata. Loaded the CSV into a local temporary table to preserve nulls and types. Tested the import against a local temporary ledger with one existing payment. It inserted 56 of 57 and skipped the existing payment, inserted zero on rerun and preserved all non-ID fields. The production insert was not run.

### 2026-12-11 — Prepare development configuration for review

- **Scope:** `.gitignore` excludes local test artifacts. `.env.dev.example` contains example settings. `config.py` accepts a connection URI and validates the receipt table setting. `routes.py` uses a quoted table identifier for receipt inserts. `.github/workflows/azure-webapp-dev.yml` describes the separate development deployment. `README.md`, `AGENTS.md`, and `context.md` document setup, architecture and the repository workflow.
- **Publication:** Replaced historical receipt and onboarding examples with synthetic or generalized examples in `context.md`. The original notes, environment credentials and one-time data import remain in ignored local files. Removed a temporary request debug print from the review diff.
- **Database and API impact:** The existing receipt contract and production table default are preserved. No database migrations or production operations were performed.
- **Validation:** Checked the development workflow YAML, database URI and legacy settings, table identifier validation, request authentication and a synthetic receipt insert into a temporary local PostgreSQL table with OCR mocked. Hosted deployment and live receipt ingestion remain outside this check.

### 2026-12-11 — Target the upstream repository for review

- **Decision:** Prepare the receipt configuration changes on the current upstream `main`. Upstream already requires `DATABASE_URL`, TLS and a connection timeout. Those connection requirements supersede the individual-setting fallback described in earlier entries.
- **Changes:** Carried over `.gitignore`, `.env.dev.example`, the development deployment workflow, `AGENTS.md`, and the receipt insert routing in `routes.py`. Applied the table selector to upstream's `config.py` and documented development setup in `README.md` and Section 12 of `context.md`.
- **Database and API impact:** The upstream database connection and receipt API contract are preserved. This review does not perform a deployment, migration or production write.
- **Validation:** Checked the upstream TLS and timeout arguments, table validation, workflow YAML, request authentication, and a synthetic receipt insert into a temporary local PostgreSQL table with OCR mocked. Confirmed the production workflows and `db.py` match upstream.

### 2026-12-11 — Remove the environment template from upstream PR #2

- **Changes:** Removed `.env.dev.example`, the development environment template. Updated `README.md` and Sections 11, 12 and 19 of `context.md` to document local configuration through the ignored `.env`.
- **Database and API impact:** Documentation and template removal only. Runtime settings, database behavior, and deployment workflows are unaffected.
- **Validation:** Checked the PR diff for template paths and the current setup instructions for stale references. Application tests were outside this documentation-only change.

### 2026-12-12 — Restore post-commit receipt archiving in the current checkout

- **Status.** Implemented locally after finding that the current clone on `main` contained the earlier merged development configuration and lacked the uncommitted archiving work.
- **Decision.** Commit the receipt row and temporary image together in PostgreSQL. Upload the original image to the owner's private Azure container only after commit and retry against the committed row.
- **Files.** `routes.py` handles receipt inserts and replays. `services/receipt_images.py` processes the queue and uploads to Blob Storage. `main.py` manages worker lifecycle. `config.py` and `requirements.txt` wire storage settings and SDK dependencies. `supabase/migrations/20261211193147_receipt_image_uploads.sql` creates the queue. `tests/test_receipt_images.py` and `pytest.ini` cover ingestion and delivery. `.gitignore` excludes CLI cache. `README.md` documents activation. Sections 2, 4, 13, 17 and 19 of `context.md` reflect the storage decision.
- **Database and API impact.** The migration adds a private queue linked to the existing integer ID and preserves the ledger schema and historical rows. The archive setting enables the additive `transaction_id` and `image_upload_status` response fields.
- **Validation.** Six tests passed using disposable local PostgreSQL and the cached Azure SDK with Blob calls mocked. They checked commit failure, retry, startup recovery, concurrent identical submissions, legacy response compatibility and create-only Blob delivery. The approval service declined the package download because of a usage limit. Local cached wheels provided the SDK without a download. Hosted storage delivery was outside the local checks.
- **Rollout.** Hosted staging validation, production migration and activation remain pending. No production settings, resources or rows were modified.

### 2026-12-12 — Discuss backend directory layout

- **Proposed.** Group FastAPI code by business module and keep provider clients separate. Section 11 of `context.md` records how the suggested layout maps to the existing repository.
- **Scope and validation.** Reviewed the current file tree and application entry points. Only `context.md` changed for this discussion. No files were moved, runtime tests run, or database or API changes made. Owner review is pending.

### 2026-12-12 — Discuss user JWT authentication

- Proposed the Angular, Supabase Auth and FastAPI responsibilities in Section 12 of `context.md`. Inspected the current API key dependency in `routes.py` and reviewed Supabase JWT documentation. This is a design proposal. JWT implementation and runtime validation are pending. No API or database changes.

### 2026-12-12 — Review the owner's layered backend proposal

- Compared the proposed routes, controllers and shared helpers with the receipt handler, upload worker and database context manager. Section 11 of `context.md` records the alternative for discussion. Only documentation changed. Runtime tests were outside this design review. The final layout and any refactor remain pending.

### 2026-12-12 — Recommend the feature-first target tree

- Updated the example tree in Section 11 of `context.md` after checking the current checkout. The proposed structure keeps one router per category and puts receipt persistence and delivery together. The owner has yet to approve a refactor. Documentation only, with no API, database or deployment changes.

### 2026-12-12 — Approve the backend directory layout

- Section 11 of `context.md` records owner approval of the existing feature-first proposal. The refactor remains pending. Documentation only, with no runtime, API or database changes.

### 2026-12-12 — Confirm voice agents on the roadmap

- Updated Sections 2 and 16 of `context.md` to record the owner's direction. Timing and implementation remain open. Documentation only, with no API or database changes.

### 2026-12-12 — Include voice in the backend layout

- Updated Section 11 of `context.md` to place voice workflows alongside the other feature modules and provider clients under integrations. The existing business modules own the operations invoked by voice. Reviewed the target tree and current repository files. Implementation remains future work. Documentation only.

### 2026-12-12 — Build the Angular frontend from the Stitch export

- **Scope.** Created `D:\frontend` outside the FastAPI checkout. Frontend changes include nine routed feature templates and their interactions in `src/app/features/`, shared screen behavior and the live status view in `src/app/shared/`, session and API handling in `src/app/core/`, routes and bootstrap files, compiled Tailwind configuration, runtime config, the supplied design reference, setup docs and Playwright tests. Section 10 records the integration status.
- **Database and API impact.** Preview actions are local. The configured live path signs in through Supabase and probes FastAPI with a bearer token. Live operation screens require business endpoints and server-side authorization. No backend runtime, production database, or deployment changes.
- **Validation.** Angular 22.3.3 production build passed. All 13 Edge Playwright cases passed after iteration. All nine templates matched the source screen text and CSS class sequences. Browser cases use the preview and an unauthenticated live configuration. Live authentication and end-to-end business data remain unverified.

### 2026-12-12 — Assess implementation and add operational probes

- **Implemented locally.** The existing Azure entry point loads the receipt API. The receipt archive has a local migration and worker. Angular has nine routed screens with preview interactions, a Supabase sign-in call and a bearer-token client. Live operations use a shared status view.
- **Pending.** The working tree contains the receipt archive migration. The remaining business schema, API JWT authorization, tenant-scoped endpoints, live screen integration, document workflows and Laya remain open. Hosted staging, recovery rehearsal and deployment remain unverified.
- **Files and impact.** `config.py`, `main.py` and `app/modules/health/router.py` add two GET routes and configured CORS. `.env.example` and `README.md` describe isolated setup. `tests/test_health.py` covers the probes and `tests/test_receipt_images.py` repairs the commit-failure fixture. `decisions.md` records implementation order. Sections 2, 12 and 19 of `context.md` record the assessment. The probes require no schema changes.

### 2026-12-12 — Add business identity and the authenticated profile

- **Schema.** `supabase/migrations/20261212123840_business_membership.sql` adds businesses, profiles linked to Supabase Auth, and active or inactive memberships. Authenticated roles receive scoped reads. The migration has no ledger dependency.
- **API and frontend.** `app/integrations/supabase_auth.py` verifies Supabase asymmetric JWTs using `PyJWT[crypto]` pinned in `requirements.txt`. `app/core/auth.py` handles bearer requests. `app/modules/users/router.py` adds `GET /api/v1/me`. `main.py`, `config.py`, `.env.example` and `README.md` wire and document the feature. The sibling frontend changes are `src/app/core/backend.ts`, `src/app/shared/live-operations.ts`, `public/config.json`, `README.md` and `tests/screens.spec.ts`. They use the authenticated profile endpoint on live routes and define the connection settings. `decisions.md` and Sections 2, 5, 10, 12 and 19 of `context.md` record the implementation.
- **Validation.** Sixteen Python tests passed, including the receipt and probe regressions and the signed token cases in `tests/test_user_auth.py`. `tests/sql/business_membership.sql` passed against disposable local PostgreSQL with Supabase role and Auth stand-ins. It checked active member isolation, non-member and anonymous reads, escalation denial, unique membership and the Auth user foreign key. Fifteen Angular Playwright cases passed, including bearer-header, active profile and access-denied checks using intercepted responses. The Angular production build passed.
- **Remaining.** Owner-controlled account provisioning, reset UI, hosted JWKS and RLS verification, database role provisioning, audit triggers, and the rest of the business modules. No deployment or production migration ran.

### 2026-12-12 — Add backend CI checks

- `.github/workflows/backend-checks.yml` runs Python syntax checks, pytest and the membership policy SQL against an ephemeral PostgreSQL service. `decisions.md` and this section of `context.md` record the scope. Local YAML parsing, Python syntax checks, pytest and the PostgreSQL policy test passed. The GitHub-hosted job is unverified. The workflow has no external database or deployment credentials.

### 2026-12-12 — Confirm business roles, client status and agreements

- **Decisions.** Owners and admins have equal business CRUD within their own business. Clients use active or inactive status. One agreement is allowed per contractor per project. Payment categories and split payments remain deferred.
- **Files and impact.** Updated the locally tested membership migration, `supabase/migrations/20261212123840_business_membership.sql`, to accept the two roles. Updated the profile contract in `app/modules/users/router.py` and the sibling frontend type in `src/app/core/backend.ts`. Updated `tests/test_user_auth.py` and `tests/sql/business_membership.sql`. Recorded the decisions in `decisions.md` and Sections 5 and 17 of `context.md`. Client and engagement constraints will ship in their respective migrations.
- **Validation.** Nine authentication tests passed. The disposable PostgreSQL policy test passed, including denial of unsupported roles and isolation between businesses. Angular TypeScript checking passed. Hosted changes remain pending.

### 2026-12-12 — Implement tenant-scoped directories and client workflow

- **Database.** `supabase/migrations/20261212131813_business_directories.sql` adds the client, project, base workforce, agreement and audit tables. `supabase/migrations/20261212132420_client_contacts_and_aliases.sql` adds client contacts and verifiable aliases. Composite foreign keys enforce tenant ownership and contractor eligibility. The agreement unique constraint prevents multiple agreements for one pair. Audit triggers record directory changes and omit contact information, addresses and notes from snapshots. These migrations leave the ledger schema alone.
- **API.** `app/core/business_access.py` scopes each operation to a locked active membership. `app/modules/directories/schemas.py`, `repository.py` and `router.py` expose CRUD with matching permissions for owner and admin. `app/modules/audit/router.py` exposes read-only history. `main.py` registers the routers.
- **Angular.** In the sibling directory, `src/app/core/backend.ts`, `src/app/features/clients/live.ts`, `src/app/features/clients/live.html`, `src/app/features/clients/related.ts`, `src/app/features/clients/related.html`, `src/app/routes.ts` and `src/app/shared/live-operations.ts` wire the live client, contact and alias workflows. The preview uses the existing Stitch templates. The live view uses the same design tokens and separate Angular forms templates.
- **Validation and documentation.** `tests/test_directories.py` passed API and policy checks with synthetic records and a disposable local database. `tests/sql/business_membership.sql` supports roles already installed in the isolated test cluster. The browser test in the sibling `tests/screens.spec.ts` passed client CRUD, contact management and alias verification using intercepted responses. An editor label was given an explicit association after the first browser run could not locate the status field by its accessible name. `README.md`, `decisions.md` and Sections 2, 5, 10, 11 and 19 of `context.md` record the work.
- **Remaining.** Project, workforce and agreement CRUD are foundational and need live screens, subtype rules, assignments and related workflows. User provisioning, vendors, events, attendance, reminders, ledger context, documents, dashboard, Laya and hosted deployment gates remain open. No production changes executed.

### 2026-12-12 — Add Angular password recovery

- **Decision and changes.** Use Supabase recovery email with an exact same-origin `/reset-password` callback. Show the new-password form after the Supabase recovery event. Sibling frontend changes are `src/app/core/session.ts`, `src/app/routes.ts`, `src/app/features/login/screen.html`, `src/app/features/login/reset-password.ts`, `tests/screens.spec.ts` and `README.md`. Sections 2 and 19 of `context.md` record the change. No backend credential or schema changes.
- **Validation.** All eighteen Playwright cases passed after the recovery forms exposed validity as signals for zoneless change detection. The reset tests intercept the Supabase email request and callback account calls.
- **Remaining.** Hosted recovery email delivery and callback configuration require a separate Supabase staging environment.

### 2026-12-12 — Add vendor and vendor alias APIs

- `supabase/migrations/20261212132930_vendors_and_aliases.sql` adds vendors and tenant-scoped aliases. Aliases default to unverified and reject duplicates for the same vendor. RLS and audit triggers match the client directory. `app/modules/directories/schemas.py`, `repository.py` and `router.py` provide the versioned CRUD routes and vendor filter. `tests/test_directories.py` tests the vendor and alias API. `README.md`, `decisions.md` and Sections 5, 11 and 19 of `context.md` record the change.
- Nineteen Python tests passed using the disposable database, including cross-business vendor link rejection and the receipt regressions. Live Angular vendor integration, hosted migration and validation remain pending.

### 2026-12-13 — Connect the live project directory and project details

- **Database and API.** `supabase/migrations/20261213023056_project_milestones_and_aliases.sql` adds tenant-scoped milestones and verifiable project aliases with the directory RLS and audit triggers. The milestone trigger records completion and reopening. `app/modules/directories/schemas.py`, `router.py` and `repository.py` expose paginated CRUD under `project-milestones` and `project-aliases`, with `project_id` filtering where applicable. The transaction ledger is outside the migration.
- **Angular.** Sibling files `src/app/features/projects/live.ts`, `live.html`, `details.ts`, `details.html` and `project-api.ts` add the project directory, searchable client assignment, location and stage editing, milestone editing and alias verification. `src/app/core/backend.ts`, `src/app/routes.ts` and `src/app/shared/live-operations.ts` connect the API and navigation. Live views use the existing theme tokens and separate Angular templates. The Stitch preview remains available.
- **Validation.** Twenty backend tests passed. `tests/test_directories.py` covers cross-business project references, milestone completion preservation and reopening, alias verification and duplicate rejection, and referenced-record deletion protection. Nineteen Playwright cases passed including the project and related-record workflow with intercepted API calls in sibling `tests/screens.spec.ts`. The Angular production build passed.
- **Documentation and remaining work.** Updated `README.md`, `decisions.md` and Sections 2, 5, 10, 11 and 19 of `context.md`. Project assignments, workforce subtype details, agreements UI, project documents and hosted verification are pending. Local testing exercised the migrations in disposable PostgreSQL. No production deployment or data changes occurred.

### 2026-12-13 — Publish current and target relationship diagrams in the repository

- **Files.** Added `docs/data-architecture/README.md`, editable `current.mmd` and `target.mmd` sources, and rendered `current.svg` and `target.svg` diagrams. Linked them from Section 6 of `context.md`.
- **Decision.** The current diagram uses actual foreign keys from the migration reproduction. The target diagram retains the approved application model and marks categories as deferred. Audit identifiers and the receipt queue are described alongside the diagrams.
- **Validation and impact.** Applied all repository migrations to a disposable PostgreSQL database with the documented receipt ledger and an Auth stand-in. Inspected 17 tables and 17 foreign keys, then removed the test database. Both Mermaid sources rendered and the visual output was inspected. This was documentation work. The hosted schema was outside the inspection and there were no application, API or production changes.

### 2026-12-13 — Reconcile the shared architecture discussion with the repository

- **Findings.** The later design in the discussion keeps one ledger, `public.transactions_live`. Workforce covers employees and individual project contractors, with vendors separate. A contractor agreement links the project and workforce member directly. The project and workforce links also provide the future payment trace. Database triggers capture audited changes. Laya follows verified alias matching and feeds manual review when context stays unresolved. The voice agent and Power BI stay on the roadmap.
- **Scope.** Updated Sections 8, 14 and 19 of `context.md` to carry the owner's later deferral of categories and split payments into the ledger implementation order. The existing diagrams remain applicable. No application, API, migration or production changes.
- **Validation.** Compared the later decisions in the shared conversation with the repository migrations, architecture notes and decision log. Existing migrations enforce tenant-scoped directory links and the contractor agreement uniqueness rule. Ledger enrichment, workforce subtypes, assignments, attendance and Laya remain pending. Runtime tests were outside this design review.

### 2026-12-13 — Implement site operations and the business-wide agent question workflow

- **Owner decisions.** Enrich the integer-keyed `public.transactions_live` ledger in place. Add per-business categories and configurable required links. Defer split payments. Keep project activity independent of project stage. Use the shared clarification repository for questions from any supported agent.
- **Database.** Added `supabase/migrations/20261213141614_site_operations.sql`, `20261213141617_agent_questions.sql`, `20261213141737_ledger_context.sql` and `20261213141820_business_activity.sql`. They cover workforce profiles, attendance, assignments, aliases, ledger classification, agent questions and operational records. Tenant-scoped references protect business links. Private queues support post-commit file delivery and missing-context questions. Existing unowned receipts require verified business attribution.
- **API.** Updated `config.py`, `main.py`, `routes.py`, `services/receipt_images.py`, `app/core/business_access.py` and `app/modules/directories/{router,schemas,repository}.py`. Added `app/modules/ledger/router.py`, `app/modules/files/router.py` and `app/modules/clarifications/{router,worker}.py`. Members can manage site operations and ledger context, record manual transactions, and answer questions through validated domain updates with an audit trail. Receipt image persistence follows the ledger commit.
- **Angular.** Updated sibling `D:/frontend/src/app/core/backend.ts`, `routes.ts`, `features/projects/live.{ts,html}`, `shared/live-operations.ts`, `shared/operation-forms.ts`, `shared/operations-screen.{ts,html}` and generated `src/generated.css`. Live screens support project locations and alias search, workforce, attendance, ledger categories, missing-context questions and business operations. Browser coverage is in `D:/frontend/tests/{operations,screens}.spec.ts`. The frontend is outside the backend Git checkout.
- **Documentation.** Updated this `context.md`, `decisions.md`, `README.md` and `docs/data-architecture/{README.md,current.mmd,current.svg,target.mmd,target.svg}`. The migration-based ERD includes the authentication fixture and three private queues. The target ERD shows the application model.
- **Rollout.** Local implementation only. Hosted migration rehearsal, verification of historical receipt ownership, private Azure delivery, production authentication and deployment remain outstanding. Voice and Laya integrations remain future work.
- **Validation.** All 24 backend tests passed, including the new cases in `tests/test_directories.py`. All 22 Playwright tests passed with one worker after two timeouts during an earlier concurrent run. The Angular production build succeeded. A separate browser smoke test used the production bundle, signed JWT, FastAPI and disposable PostgreSQL to create a category and ledger entry, answer a pending question, and verify the remaining vendor requirement and verifier ID. Reproduced 31 tables and 63 foreign keys and rendered both diagrams. Azure delivery tests used a storage double.

### 2026-12-13 — Reproduce the application stack for local integration testing

- **Decision.** Use a separate Supabase CLI PostgreSQL database with the same `public.transactions_live` table name as Azure. Rebuild the documented legacy schema and then apply the repository migrations in order. Seed a synthetic business and owner through local Supabase Auth. Use Azurite for private blob delivery and a synthetic Azure Read HTTP response for OCR.
- **Infrastructure.** Added `dev/local/{stack.ps1,run.py,supabase.json,compose.yaml,legacy-ledger.sql,browser-smoke.cjs,README.md}`. The launcher creates the local migration workspace, builds Angular, and serves it with FastAPI on port 8010. Generated development configuration, credentials, and signing keys are under the ignored `.local-dev/stack`. Azure App Service uses its own environment settings and standard entry point. Neither hosted access nor a production data export was required.
- **Application and documentation.** Added a numeric loopback-only TLS override in `config.py` and `db.py`, retaining required TLS as the default. Updated `tests/test_directories.py` to share the legacy ledger bootstrap and use the explicit local override. Updated this `context.md`, backend `README.md`, and sibling `D:/frontend/README.md` to document the local startup, database and service URLs, smoke checks, and stop procedure.
- **Validation.** PostgreSQL 17 applied the local baseline and all 10 shared migrations. Catalog checks found 27 application tables and 63 foreign keys across the application and private schemas. A stop and restart restored the local database and found no pending migrations. All 24 backend tests passed. The Angular production build succeeded. The smoke command passed real Supabase password sign-in and FastAPI membership, synthetic OCR parsing, ledger insertion, and byte-for-byte archive retrieval from Azurite. Edge verified that the Angular guard redirected to login, that client creation reached FastAPI, and that the row reappeared after reload. Local receipt inserts also generated pending questions. Mailpit returned HTTP 200. The first browser run exposed a Starlette exception import mismatch in the local static route fallback, which was corrected and verified in the passing run.
- **Boundaries.** This is a reproduction from the checked-in schema, not a catalog comparison or production data copy. Hosted authorization, Azure managed identity, and live OCR still need staging validation. Docker Desktop published the Supabase ports on all host interfaces despite the loopback bridge setting. The runbook records that limit. FastAPI and Azurite use explicit loopback binds.

### 2026-12-13 — Handle a duplicate local server launch

- **Changes.** Updated `dev/local/stack.ps1`, `dev/local/README.md`, and this `context.md`. Serve checks ports 8010 and 8011 before building Angular. It reports an existing ready instance or identifies the conflicting listener. There are no database, API contract, or deployment changes.
- **Validation.** Confirmed the existing local process held both ports and returned HTTP 200 from readiness. Running serve again reported the existing URL and exited successfully before rebuilding. A simulated unrelated listener on port 8011 produced the expected port and PID diagnostic.

### 2026-12-13 — Connect the established Angular workspace to live data

- **Decision.** Live sign-in opens the Home Dashboard in the Angular checkout at `D:/frontend`. Use the established Stitch navigation and design tokens in live routes. Replace illustrative totals with data scoped to the selected business. Contractor dues and Laya metrics still need live data sources. The dashboard uses pending reminders and agent questions where the UI has operational data.
- **Backend.** Added `app/modules/dashboard/router.py` and registered `GET /api/v1/businesses/{business_id}/dashboard` in `main.py`. The endpoint uses active business membership and returns 30-day financial totals, six chart buckets, open review counts, active project summaries and events for the current India business day. The shared data model and migrations did not need changes.
- **Angular.** Updated `D:/frontend/src/app/routes.ts` and `core/backend.ts`. Replaced `shared/live-operations.ts` with `features/home/live.{ts,html}` and the shared `workspace-frame.{ts,html}`. Updated `features/clients/live.{ts,html}`, `features/projects/live.{ts,html}`, and `shared/{operation-forms.ts,operations-screen.ts,operations-screen.html}` for navigation, business selection, project cards, the events timeline, and transaction review and manual entry. Updated `D:/frontend/tests/screens.spec.ts` for project cards. Tailwind generated the stylesheet during build.
- **Validation and documentation.** Updated `tests/test_directories.py` for cross-business dashboard isolation and aggregate results, and `dev/local/browser-smoke.cjs` to check the live dashboard and active client count after creating a client. All 25 backend tests and all 22 Angular browser tests passed. The production build succeeded. The local smoke run passed against actual Supabase Auth and PostgreSQL with receipt archiving in Azurite. Desktop and mobile checks verified the rendered dashboard, navigation and Quick add drawer. Restarted the local app on port 8010. Updated this `context.md`, `dev/local/README.md`, and `D:/frontend/README.md`.

### 2026-12-15 — Assess Sellbird for trade-partner outreach

- **Recommendation.** Evaluate a reviewed list of 20 local firms before connecting a mailbox or considering integration. Evaluate opportunities by quotation requests and site visits. The owner has not approved a trial.
- **Evidence.** Inspected the [upstream repository](https://github.com/ethanplusai/sellbird/tree/b9787e43dd06f75fb000b42aab8cd611fd93abb4), its AGPL-3.0-only license notice, settings and CSV export. The default export includes risky addresses. The local client schema and directory tests support active/inactive client records and a source field.
- **Changes and validation.** Updated only `context.md` (date, Section 16 and this log). This was a source review. No installation, campaign, tests, database or API changes, or deployment. Local lead quality, mailbox suitability and applicable outreach requirements remain open before live sending.

### 2026-12-15 — Review Sellbird mailbox setup

- **Investigation.** Checked upstream mailbox configuration, Gmail OAuth, Microsoft 365 setup and mailbox tests to identify provider prerequisites and the dashboard connection check.
- **Files and validation.** Updated Section 16 and this log in `context.md`. Documentation review only. The provider and local Sellbird installation are unconfirmed. No account connection, credential access, test execution, database/API changes or deployment.

### 2026-12-15 — Publish the backend and Angular source to GitHub

- **Publication.** Publish the pending Mahendra OS backend development work on `AshruthKadira/MG_API-FAST_API-:codex/mahendra-os-backend`. Azure production deploys from `main`, so this branch is the delivery target for source review. Created the private `AshruthKadira/MG-OS-FRONTEND` repository and verified the initial Angular commit `c763f4a` on its `main` branch.
- **Files and impact.** The backend commit contains the implementation described above across `app/`, configuration and receipt services, the SQL migrations, local stack scripts, tests, backend checks, and architecture documentation. Updated the backend `README.md` and this `context.md` with the repository link and environment guidance. The frontend commit contains Angular source, Stitch design notes, tests and package configuration. Updated its `README.md` and `.gitignore`, and removed blank-line whitespace in the cash flow, client, Home, login, and Needs Context preview scripts. Environment files and generated build artifacts were excluded. Publication itself makes no database or production runtime changes.
- **Validation.** All 25 backend tests and 22 Angular browser tests passed locally. The PostgreSQL membership policy SQL and Angular production build passed. Both staged diffs passed Git whitespace checks. Production migrations and rollout remain subject to staging verification and release approval.

### 2026-12-15 — Diagnose the Azure frontend outage

- **Evidence.** GitHub run `49603372591` built the frontend and deployed it to `mahendra-os`. The public Azure endpoint returned HTTP 403 Site Disabled on the root, login and config routes. Rechecks after the owner reported starting the app still returned HTTP 403. Azure's quota, subscription and site status details were outside the available access.
- **Hosted integration.** The backend's deployed OpenAPI document lists only the receipt routes. The existing frontend workflow builds the Angular browser artifact, and the deployed GitHub revision points to preview configuration with empty backend and Supabase fields.
- **Changes and validation.** Updated only this `context.md`, including Section 12. Investigation used GitHub deployment records and public HTTP probes. No source, cloud configuration, database, deployment or production receipt changes were made. Enabling the frontend and verifying its startup are pending. Live operations still require a staged backend release and environment configuration.

### 2026-12-15 — Confirm hosted environment setting locations

- **Validation.** The public frontend still returned HTTP 403. Reviewed Angular's runtime config loader and the backend settings and auth code. The frontend reads its public endpoint and Auth values from the deployed `config.json`. The backend reads its database, Supabase issuer, CORS, and OCR configuration from server environment variables. Azure provides the Node runtime port.
- **Impact.** Updated this log only. No application, Azure, database or deployment changes.

### 2026-12-16 — Preserve the deployed receipt endpoint contract

- **Decision.** `POST /extract-receipt` must accept the deployed Shortcut request formats and return exactly the legacy success payload. Blob delivery state and transaction IDs stay behind the operations API and the private archive queue.
- **Changes.** Updated `routes.py` and `services/receipt_images.py` to keep archiving internal. A duplicate image still acknowledges the previous ingest without returning or transferring the original business's data. Updated `dev/local/run.py` to find the archived receipt by image digest through the authorized attachment list. Updated `tests/test_receipt_images.py`, `tests/test_directories.py`, `README.md` and this `context.md`. No database migration is required for this compatibility change.
- **Validation.** The revised OpenAPI operation matches Azure's public `/extract-receipt` operation exactly. All 37 local backend tests passed, including the raw and multipart upload formats, exact JSON with archiving on and off, legacy request errors, rollback, upload retry, and cross-business replay. The 413 case exposed an existing FastAPI status-code constant deprecation. The local Docker smoke was not run in this check because the Docker engine was stopped. No production receipt was submitted during verification.

### 2026-12-16 — Recheck Azure frontend startup and site status

- **Evidence.** The public `mahendra-os` URL again returned HTTP 403 Site Disabled. The latest frontend workflow run, `49603372591`, completed successfully. The workflow builds and deploys the Angular output, and the local build contains `dist/mahendra/browser/index.html`.
- **Configuration.** Use PM2 with SPA fallback to serve the Angular build on Linux Node App Service once Azure enables the site. Azure supplies the runtime port. The current build reads frontend connection settings from `config.json`. Azure site status, quotas and subscription details require access to the owner's portal.
- **Impact.** Updated this log only. Checked the public response, GitHub workflow and local build path. No code, App Service settings, deployment or database changes.

### 2026-12-16 — Review the frontend App Service stack settings

- Reviewed the owner's screenshot showing Node 24 LTS and the expected PM2 startup command in Stack settings. The public root, login and config routes still return Azure's HTTP 403 stopped page. The runtime status reason remains unverified in the Azure portal. Updated only this log. No application, deployment or database changes.

### 2026-12-16 — Compare Google Cloud hosting costs

- **Investigation.** Compared the owner's $13/month Azure plan with Firebase Hosting and Google Cloud compute in Mumbai. The Angular build and request-based FastAPI hosting can fit within their respective free allowances at low usage. At 730 hours per month, a Compute Engine `e2-micro` VM with a 10 GiB standard disk and public IPv4 is about $11.50. A continuously running Cloud Run service with 1 vCPU and 512 MiB is about $44.71 after the available free allowance. Estimates exclude taxes, usage-based network charges and existing external services.
- **Validation.** Checked published [Firebase Hosting](https://firebase.google.com/docs/hosting/usage-quotas-pricing), [Cloud Run](https://cloud.google.com/run/pricing), [Mumbai VM and disk](https://gcloud-compute.com/asia-south1.html) and [Google Cloud network](https://cloud.google.com/vpc/network-pricing) rates. Reviewed backend startup and receipt archive and clarification worker code. The enabled worker loops require a running process between requests. Confirm memory and CPU use before sizing a production VM, and validate Azure Blob authentication before moving the backend.
- **Impact.** Updated only `context.md`. The comparison leaves the hosting decision open. No runtime tests, cloud changes, deployments, database changes or API changes.

### 2026-12-16 — Prepare the Angular frontend for Cloud Run

- **Decision.** Host the Angular build on Cloud Run in Mumbai. Use a Node 24 build stage and unprivileged NGINX serving on port 8080, with request-based billing, zero minimum instances and a maximum of two. The initial release uses the checked-in sample-data preview while the authenticated operations API awaits a hosted release.
- **Files.** Added `Dockerfile`, `nginx.conf`, `.dockerignore` and `.gcloudignore` to the Angular repository. Documented deployment and live configuration in its `README.md`. Updated Section 12 and this log in `context.md`. No backend source, database, Azure configuration or API changes.
- **Validation.** The Angular production build, linux/amd64 container build and all 22 browser tests passed locally. Container smoke tests passed for direct login, projects and password-reset routes, runtime configuration headers, gzip, immutable asset caching and missing asset responses. The Cloud CLI upload allowlist check and Git whitespace checks passed.
- **Deployment status.** The owner completed Google Cloud CLI sign-in. The account exposed zero projects and zero open billing accounts. Google rejected project creation because the account has yet to accept the Cloud Terms of Service. The owner needs to complete Cloud account and billing setup before the deployment and public URL check can proceed.

### 2026-12-16 — Create the Google Cloud frontend project

- **Provisioning.** After the owner completed Google Cloud account setup, created the dedicated project `mahendra-os-frontend-ff90ba` for the Angular Cloud Run service.
- **Validation and blocker.** Cloud Billing reported `billingEnabled=false`. Google rejected activation of Cloud Run, Cloud Build and Artifact Registry because the project lacked a linked billing account. The deployment and public URL smoke tests remain pending.
- **Impact.** Updated Section 12 and this log in `context.md`. No Angular or backend source changes, database or API changes, or deployment in this step.

### 2026-12-16 — Deploy the Angular preview to Cloud Run

- **Deployment.** After Cloud Billing became active, enabled Cloud Run, Artifact Registry and Cloud Build. The source build could not read its upload with the default build service account. Pushed the already tested Linux AMD64 image to the Mumbai Artifact Registry repository and deployed it by digest without granting additional permissions. Cloud Run revision `mahendra-frontend-00001-ddg` serves all traffic with request-based billing, zero minimum instances, two maximum instances, 1 vCPU and 256 MiB RAM.
- **Validation.** Verified the public HTTPS home, login, projects and password-reset routes were rendered in Edge without Angular runtime errors. Verified uncached sample-data configuration, a 404 response for a missing asset, and the ready revision and scaling settings in Cloud Run.
- **Impact.** Updated Section 12 and this log in `context.md` and recorded the prebuilt image deployment in the Angular `README.md`. The rollout is a public frontend preview. The backend service, database and receipt API were outside the deployment.

### 2026-12-16 — Verify the hosted Angular application mode

- **Validation.** The public Cloud Run `/config.json` confirms `preview=true` and empty API and Auth settings. Reviewed the Angular session initializer and its `/api/v1/me` integration. The latest verified Azure backend inventory lists receipt routes only. The short Azure hostname did not resolve during this check, so that backend inventory was not reverified.
- **Impact.** Updated Section 12 and this log in `context.md`. Live operations remain pending a hosted operations API and matching frontend configuration. No application settings, source, database, API or deployment changes.

### 2026-12-16 — Trace the frontend-to-API connection

- **Investigation.** Angular loads `/config.json` at startup and uses `apiBase` as the origin for `/api/v1` requests. In live mode it signs in through Supabase Auth, attaches the session access token to `Authorization: Bearer`, and fetches `/api/v1/me` for the profile and active business memberships. FastAPI validates the token and queries PostgreSQL. A separate Cloud Run origin requires explicit backend CORS configuration.
- **Impact.** Reviewed the Angular bootstrap, session and backend service, the FastAPI CORS and membership handlers, and published Auth and CORS documentation. Updated this log only. No tests, production settings, API changes, deployments or database changes.

### 2026-12-16 — Confirm the backend Supabase Auth setting

- **Investigation.** Verified that remote `main` at `f1d1c6d` includes the operations API and reads `SUPABASE_URL` in addition to `DATABASE_URL`. The database connection string selects PostgreSQL. The HTTPS Supabase project origin selects the expected Auth issuer and signing keys, and must match Angular's `supabaseUrl`. The owner reported that the Azure app has `DATABASE_URL` configured and still needs `SUPABASE_URL` for live sign-in.
- **Validation and impact.** All nine local user authentication tests passed. Updated Section 12 and this log. The running Azure revision and its settings were not verified directly. No changes to Azure, database, application source or the receipt API.

### 2026-12-16 — Configure Angular from environment variables

- **Decision.** Make public environment variables the source of frontend settings in the owner's `OneDrive/Desktop/Amruth/MG-OS-FRONTEND` checkout. Local Angular uses shell variables or its ignored environment files. The Cloud Run container uses its revision environment. A shared generator supplies Angular's existing uncached `/config.json` response and preserves the local backend's same-origin configuration endpoint.
- **Files.** Added `scripts/write-frontend-config.mjs`, `Dockerfile`, `nginx.conf`, `.dockerignore` and `.gcloudignore` in the Angular checkout. Modified `package.json`, `angular.json`, `playwright.config.ts` and its `README.md`. Removed the checked-in `public/config.json` from that checkout. Updated `dev/local/README.md`, Section 12 and this log in the backend repository.
- **Validation.** The Angular production build, Linux AMD64 container build and all 22 browser tests passed. Direct tests verified preview defaults, environment-file loading, shell precedence, rejection of missing live Auth settings and secret keys, and two different configurations from the same container image. Verified no-store caching policy, Angular deep-link fallback and the Cloud Run source upload list.
- **Hosted status.** Azure exposes `/api/v1/me` and returns HTTP 401 without credentials, but its CORS preflight for Cloud Run returned HTTP 405 without an allow-origin header. The environment-backed image was built and verified locally. Publishing it requires a new Cloud Run revision. No production settings, database or receipt API changes.

### 2026-12-16 — Verify frontend production environment values

- **Validation.** Confirmed the Azure API origin from frontend configuration and the Supabase project API URL and active publishable key through the Supabase connector. The public project advertises ES256 signing keys. The Azure CORS preflight for the deployed Cloud Run origin returned HTTP 200 with the matching allow-origin header. Cloud Run still serves revision `mahendra-frontend-00001-ddg`, which predates the environment-backed image.
- **Impact.** Updated Section 12 and this log. The owner intends to enter the frontend variables in Cloud Run. No production settings, deployments, database or API changes were made during this verification.

### 2026-12-16 — Prepare GitHub CI/CD for the Angular Cloud Run service

- **Workflow and GitHub.** Added `.github/workflows/cloud-run.yml` and updated the Angular `README.md` for pull request checks and deployment after a passing `main` build. Changed `.github/workflows/main_mahendra-os.yml` to a manual Azure frontend workflow and updated its Node setup action. Committed the pipeline and the previous environment-backed frontend work together and pushed commit `77ab364` to `ci/cloud-run-frontend` in `AshruthKadira/MG-OS-FRONTEND`.
- **Google Cloud.** Created a dedicated GitHub deployer and a Workload Identity Federation provider restricted to the verified repository owner, exact repository, workflow file and `main`. Granted repository-scoped Artifact Registry Writer, service-scoped Cloud Run Developer and Service Account User on the existing Cloud Run runtime identity. Verified the provider and service IAM configuration.
- **Validation and impact.** Both GitHub workflows passed `actionlint`, and the staged changes passed Git whitespace checks. The Angular build, 22 browser tests and environment-backed container were verified during the preceding change. The branch is present on GitHub. GitHub CLI sign-in is pending before opening and verifying the pull request. A GitHub Actions run and cloud rollout remain pending. Updated Section 12 and this log. The pipeline targets the frontend service. This work made no production database, API or backend source changes.

### 2026-12-16 — Fix the first automatic Cloud Run deployment check

- **Investigation.** The owner merged frontend pull request #1. Its `main` run `49738596662` passed the Angular build and browser tests. The container built successfully, but the first HTTP request hit a connection reset before NGINX began accepting requests. The deploy job stopped before Google Cloud authentication or image upload.
- **Change and validation.** Updated frontend `.github/workflows/cloud-run.yml` to retry startup connection errors within a bounded window and report container logs if readiness fails. `actionlint`, the local container checks, and pull request #2's GitHub checks passed. Merged the workflow fix at `0484c5c` and fast-forwarded the local frontend `main`. Updated Section 12 and this log in `context.md`. No production database, API or backend source changes.
- **Deployment.** GitHub run `49739940694` passed all 22 browser tests, the container smoke test, keyless authentication, the Artifact Registry upload, Cloud Run deployment and hosted HTTP checks. Verified revision `mahendra-frontend-00002-hdx` is ready with 100% of service traffic. Public home, login and projects returned HTTP 200. The deployed config reports preview mode and empty live API and Auth settings. The owner plans to enter those variables in Cloud Run.

### 2026-12-16 — Verify prerequisites for creating an admin account

- **Investigation.** The deployed frontend config reports live mode with API and Auth settings present. Read-only inspection of production Supabase confirmed that the three membership tables do not exist yet. Reviewed the membership migration, its policy test and the backend profile endpoint. A trusted operator creates the Supabase Auth user, creates a profile using that user UUID, and assigns an active `admin` membership for the intended business after applying the reviewed migrations.
- **Impact.** Updated Section 12 and this log. Account and migration instructions only. No Auth users, memberships, schema, production settings or application code were changed.

### 2026-12-16 — Prepare the Supabase schema rollout

- **Files and decision.** Added `supabase/migrate.ps1` and `supabase/README.md`, and updated Section 12 and this log. The script delegates to Supabase CLI v3 with an explicit project ref and reuses all ten timestamped migrations. The default previews pending work, while `-Apply` runs the release. Supabase records migration versions so subsequent runs can resume without replaying applied versions.
- **Production inventory.** Read-only catalog inspection found the expected integer identity primary key and legacy columns on `public.transactions_live`, the two other receipt tables, and no migration history or application schema. The rollout adds ledger context and security policies in place. Historical business assignment and account provisioning remain separate operations.
- **Validation and impact.** Rehearsed the full schema on disposable local PostgreSQL. Confirmed 27 public application tables with the legacy fixture, preservation of an existing receipt, successful insertion using legacy receipt columns, and removal of browser-role ledger access. The real CLI previewed and applied all ten migrations locally, recorded each version, and reported no pending migrations on a second preview. Checked PowerShell preview and apply argument selection using a CLI stub. Production and hosted staging were outside the rehearsal. No production writes or API source changes.

### 2026-12-16 — Count schema objects created by the migrations

- **Validation.** A disposable migrated PostgreSQL database contained 27 public application tables with 319 columns and three private operational tables with 15 columns. The legacy `transactions_live` table accounts for one of the public tables. It grows from 13 to 32 columns. The SQL migrations therefore create 29 tables and add 321 columns, including 19 on the existing ledger. On a database without CLI migration history, the CLI also creates one three-column tracking table.
- **Impact.** Updated this log only. No production reads or writes and no application or migration changes.

### 2026-12-16 — Document CLI sign-in for the migration preview

- **Investigation.** The hosted migration preview requires Supabase CLI authentication. The local CLI reports that an access token is absent. Added the bundled Windows CLI login command to `supabase/README.md` and opened the interactive login for the operator. The preview can be retried after the operator signs in.
- **Impact.** Updated the runbook and this log. No migration, production write or application change.

### 2026-12-16 — Verify the production migration rollout

- **Deployment.** The owner ran the migration script with `-Apply` against production. Read-only catalog and migration-history checks confirmed all ten versions, 27 public application tables and 32 columns on `transactions_live`.
- **Remaining work.** Production has zero businesses and zero active memberships. Initial provisioning and signed-in API verification are pending. Updated Section 12 and this log. No production writes were performed during verification.

### 2026-12-16 — Provision the first production admin membership

- **Change and validation.** At the owner's request, created the initial business and linked the existing Supabase Auth user through a profile and active `admin` membership in one database transaction. Verified the joined production records, the role, active status and confirmed email. Updated Section 12 and this log. Signed-in API verification requires the account holder. No migration or API changes.

### 2026-12-16 — Verify current transaction ownership and classification

- **Investigation.** Read-only production counts found 2,758 ledger rows, with none assigned to a business, categorized, assigned a transaction direction, or marked verified. The ledger trigger queues classification work when a row receives business ownership. Historical ownership still requires review before backfill. No ledger writes or application changes. Updated this log only.

### 2026-12-16 — Backfill approved production receipt ownership

- **Production change.** The owner confirmed all 2,758 existing receipts belong to Mahendra Interiors and are money out. Updated `business_id` and `transaction_type` for the approved historical set in one transaction. The update targeted unassigned and untyped rows through the verified cutoff and required the expected row count.
- **Validation.** Verified all 2,758 approved receipts have the intended ownership and direction, zero remain unassigned, and the trigger queued 2,758 classification jobs. No rows were marked verified. Updated this log. No API or schema changes. Automatic assignment of new receipts is a separate backend setting.

### 2026-12-16 — Clear classification jobs from the historical backfill

- **Production change.** At the owner's request, removed the 2,758 pending classification jobs created by the historical backfill. Matched the backfill timestamp and receipt cutoff in the private queue.
- **Validation.** All 2,758 historical receipts still have the approved ownership and `money_out` direction. Zero jobs for those receipts were queued at verification. Future ledger updates can enqueue them through the existing trigger. Updated this log. No receipt rows, application code or schema changed.

### 2026-12-16 — Record the remaining owner onboarding and classification work

- **Owner onboarding.** Complete the business-owner questionnaire and use confirmed answers to populate categories, aliases and relevant business records. The supplied Word file contains a final database decisions summary. Its extracted body does not contain questionnaire fields. Its 26-table planning figure predates the verified 27 public application tables.
- **Laya.** Complete and validate the asynchronous transaction categorization pipeline on owner-reviewed examples. The existing worker creates missing-field clarification records. Laya inference, validation, and measured rollout remain pending. The owner previously requested that the historical receipt batch stay out of the classification queue.
- **Sarvam.** Add a daily owner clarification call using business-scoped pending questions and capture structured answers for the existing website review and audit workflow. Confirm the owner's calling preferences and test the agent and telephony before enabling a schedule. This is roadmap work. Updated this log only, without application, production or queue changes.

### 2026-12-16 — Identify icon opportunities in the live Angular UI

- **Investigation.** Compared live route templates, the shared operations screen and section definitions, the existing Material Symbols usage, and related Playwright selectors. The sidebar, mobile navigation and dashboard metric cards already use icons. The highest-impact gaps are shared section and action buttons, project and client search and record actions, ledger and clarification states, document transfers, and attendance and reminder cues. Secondary opportunities include dashboard follow-up links, milestones, alias verification, empty states and password recovery.
- **Impact.** Source review only. Updated this log. No UI, test, API, database or deployment changes.

### 2026-12-16 — Add the high-priority live frontend icons

- **Frontend files.** Added `src/app/shared/ui-icon.ts` and the shared alignment style in `src/styles.css`. Updated `src/app/shared/operations-screen.{ts,html}`, `src/app/features/clients/live.{ts,html}` and `src/app/features/projects/live.{ts,html}` in the Angular checkout. Shared operations now show icons for add, upload, edit, delete, download, refresh and pagination. Cash Flow and Needs Context use direction, status and review action icons. Client and project directories use search, filter and record action icons, and the project map link uses a location pin.
- **Validation.** The production Angular build and whitespace checks passed. Added a regression in `tests/operations.spec.ts` for the direction and context icon mappings and the accessible Review label. The initial browser run passed 21 checks including the new regression, with login and attendance timing out. Both passed on a serial retry. Updated Section 10 and this log. Local frontend work only, with no API, database or deployment changes.

### 2026-12-16 — Add subtle interaction sounds to the signed-in workspace

- **Frontend files.** Added `src/app/shared/interaction-sound.ts` for a short low tab tick and higher icon tap, synthesized through Web Audio after a user interaction. Updated `src/app/shared/workspace-frame.{ts,html}`, `src/app/shared/operations-screen.html` and `src/app/features/home/live.html` to recognize workspace navigation, section tabs, chart periods and icon actions. The header Sound feedback toggle defaults to enabled and persists locally. A single delegated listener prevents duplicate cues for icon-bearing tabs.
- **Validation.** Production Angular build and all 24 browser tests passed. The new `tests/operations.spec.ts` case used simulated Web Audio to check keyboard activation, distinct cues, muted and disabled interactions, tab reselection, and preference persistence. Physical iPhone sound was outside the local test. Updated Section 10 and this log. Local frontend work only, with no API, database or deployment changes.

### 2026-12-16 — Prepare frontend and backend changes for GitHub review

- **Frontend.** Opened [PR #3](https://github.com/AshruthKadira/MG-OS-FRONTEND/pull/3) against `main` for the high-priority icons and workspace sound feedback. The Angular production build and all 24 local browser tests had passed on this change set.
- **Backend.** Prepared the migration wrapper, runbook and operational context for review against `main`. Updated the runbook to use interactive text mode for Supabase CLI login, matching the command that resolved the owner's JSON-mode login issue. This PR does not add a database migration or change a backend route.
