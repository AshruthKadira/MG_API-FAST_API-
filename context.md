# Mahendra OS — Engineering and Database Context

**Business:** Mahendra Interiors

**Purpose:** Repository context for developers and coding assistants working on the existing FastAPI backend.

**Status:** Architecture, local implementation evidence and release plan. Hosted verification is tracked separately.

**Last updated:** 2026-12-27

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

The company's portfolio describes residential and commercial interior design in Hyderabad, including custom furniture, lighting, renovations and project management. The local promotional film uses illustrative design concepts. Its imagery is unsuitable as evidence of completed client projects.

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
| Frontend | Angular preview and authenticated live modes. Live screens cover clients, projects, workforce, attendance, vendors, events, reminders, documents, categories, ledger review, agent questions and audit history. Home provides navigation. The Business Metrics screen is under review. |
| Authentication | Supabase JWT verification and the active membership profile endpoint work in local tests. Angular includes a recovery flow. Hosted verification, recovery email delivery and user provisioning remain pending. |
| File storage | Private Azure Blob for receipts, documents and transaction attachments. Database queues persist bytes until delivery. Hosted access and recovery rehearsal remain pending. |
| Deep analytics | Power BI planned for a later phase |
| Voice agents | Sarvam managed outbound voice standup integration is live. Both voice migrations are applied in production as of 2026-12-23; the deployed structured-update backend is schema-compatible. The 2026-12-22 morning call is recovered for review and the evening callback was received at 21:29:18 IST. The December 23 morning slot failed before the second migration was applied. Scheduler continuity and the next live call require verification. Aarti version 4 is the last verified active version; draft version 5 requires secure lookup credential binding, publication and runtime verification. |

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
6. Use deterministic Python parsing and database lookups, with Laya for ambiguous classification. Generative conversation is limited to the owner's approved Sarvam voice workflow. As approved on 2026-12-22, authenticated calls with explicit owner identity and confirmed structured answers may apply validated business updates automatically. Ambiguous, conflicting, unverified and unsupported answers require review.
7. Employees and contractors are both workforce members. A contractor is an individual engaged for project work, not necessarily a company. Vendors are suppliers and are managed separately.
8. Preserve the original transaction `message` and imported receipt data. Classification must enrich business context rather than overwrite original evidence.
9. Required transaction context depends on its category; NULL does not always mean incomplete.
10. Use PostgreSQL-triggered audit logs for business data changes. Keep business events separate from audit history.
11. Use aliases to resolve informal names; never silently merge distinct entities or automatically trust unverified aliases.
12. Use one business-scoped `ai_clarifications` repository for questions from AI agents. Resolving a question validates the target and writes the answer and business change atomically. The voice workflow keeps minimal call records privately, applies confirmed structured answers to unchanged targets, and attaches remaining proposed answers to matching pending questions. Deep analytics remains future work.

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
    API <-->|Outbound call and authenticated outcome| VOICE[Sarvam daily voice standup]
    VOICE <-->|Phone conversation| OWNER[Business owner]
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
| amount | numeric(12,2), confirmed in production on 2026-12-27 |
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
| classification_method | text nullable | rule_based, laya, manual, hybrid, voice_agent (structured voice callback deployed, live extraction verification pending) |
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

- For payment-purpose discovery, keep proposed spelling variants separate from broader expense groups. Preserve payment stage (advance or balance) alongside the stated purpose. A trade can refer to labour, materials or both. A generic expense word, personal label or payment-app message alone needs review. The message-only vocabulary assessment is exploratory and has no automatic classification or category creation effect.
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

The structured voice callback fills missing ledger context only against the saved call-time row reference and version. Known receipt amounts, directions and original messages are preserved. New payments require explicit confirmation that the payment occurred and is unrecorded, a positive exact INR amount and direction. Potential duplicates, stale rows, ambiguous references and contradictory fields remain for review. Matching pending questions can be resolved atomically with the ledger change and voice-call audit provenance. The backend and schema are deployed; actual structured extraction in a live call remains pending.

The owner confirmed that every Apple Shortcuts receipt represents money spent. The business-owned receipt insert sets `transaction_type='money_out'` with `source='apple_shortcuts'`; the category and other required context still need resolution. This correction is implemented locally and awaits backend release. Manual transactions can use either direction.

## 9. Laya integration — current AI scope

Laya is a local decision model, not a generative LLM. The existing low-resource Lubuntu server should primarily perform inference; Python orchestration remains in FastAPI. Do not assume the server's exact API schema, checkpoint version, supported token budget or confidence calibration without testing it.

### Proposed onboarding architecture

- FastAPI saves each receipt through the existing endpoint. A background process discovers eligible committed receipts for opted-in businesses and schedules private inference jobs by integer ledger ID. The first rollout considers new receipts only. The historical backfill stays out of classification. The existing `mg_private.ledger_question_jobs` worker reconciles missing-field questions independently.
- FastAPI parses messages, looks up exact project codes and verified same-business aliases, and prepares a short list of allowed candidates for unresolved fields. The first pilot focuses on `category_id` for receipts with known direction. Use owner-confirmed category definitions, examples and required-field rules. Send only the context needed to choose a category, with an explicit unknown option.
- A single worker on Lubuntu claims time-limited jobs from authenticated FastAPI endpoints over outbound HTTPS, runs the installed Laya model locally, and reports the candidate, available uncertainty signals and model version. FastAPI manages retries and expiring leases, rejects stale or duplicate results, and validates suggestions against current ledger state and business rules. Keep operational job states independent of the ledger completeness state computed by PostgreSQL.
- Start with offline evaluation and then suggest categories through the existing pending `ai_clarifications` row. Enrich the existing question for that receipt and field, including when result and question generation run concurrently. The owner or admin confirms or corrects in Angular Needs Context through the audited resolution endpoint. Model results never write ledger values during the pilot. Use measured precision and coverage per field and checkpoint to inform any later automation decision. Some current Laya versions expose an explicit review route, so assess it only after verifying the installed contract. The earlier confidence threshold is a proposal for evaluation, with no automatic writes authorized by this design.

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
- The owner plans to use Tailscale for access to the Laya host from a second laptop. For the development test, bind the confirmed Laya HTTP service to `127.0.0.1`, use Tailscale Serve for tailnet HTTPS, and verify its real model endpoint from the second device. Access is governed by the tailnet policy. The outbound worker remains the proposed Azure integration. Direct Azure calls would require tailnet connectivity for the caller.
- Implement bounded timeouts, retries/backoff, job recovery, idempotency and concurrency protection. A failed classification must never roll back an already saved financial transaction.
- Do not transmit unnecessary bank information or private data to the model.
- The dashboard may show actual model connectivity and measured results, but must not fabricate model metrics or accuracy.

## 10. Angular frontend scope

The owner designated `C:/Users/kadir/OneDrive/Desktop/Amruth/MG-OS-FRONTEND` as the frontend checkout for the Projects filter change. The earlier sibling checkout at `D:/frontend` is a separate working copy of the same private GitHub repository, [MG-OS-FRONTEND](https://github.com/AshruthKadira/MG-OS-FRONTEND). The first implementation ports the nine supplied Stitch screens into routed feature components with a shared screen component and locally compiled design tokens. Preview data and actions are local to the browser. Live configuration uses Supabase sign-in and a bearer-token API client. Live operations depend on the backend's JWT validation, authorization and business endpoints.

Live sign-in opens the Home Dashboard with the Stitch workspace navigation and business-scoped metrics, cash flow chart, active projects and activity for the current India business day. The dashboard reports 30-day financial totals and excludes transactions whose direction is unknown. Pending reminders and clarification counts come from the business records. The selected business carries across live routes during the session. Projects use cards and support maps, locality, codes, aliases, milestones and independent stage/status. Workforce includes type-specific profiles, aliases, assignments, agreements and attendance. Cash Flow manages categories and the ledger. Needs Context exposes incomplete entries, pending agent questions and answered history. Business Activity includes an event timeline, participants, reminders, files and audit history. Runtime configuration can also load the original design preview with example data.

The live Projects directory uses In Progress and Completed as its stage filters, with All projects to clear the selection. Changing the selection reloads the first page. Following the owner's frontend-only instruction, the project API client reads the existing business-scoped search results in bounded batches, filters on `project_stage` and returns pages of 25 matching projects with a one-record lookahead. An unfiltered request fetches only the requested page and lookahead. The previously proposed additive backend stage-filter query was reverted locally. Project edits still support the full lifecycle and directory status. The current implementation is in the owner-designated frontend checkout.

Desktop-first, mobile-friendly operations application. Use simple UI for the owner, searchable selectors and verified aliases. Maintain an operational home dashboard rather than replicating Power BI.

The authenticated Business Metrics screen is linked from the workspace and Home. It displays the three North Stars, recorded net cash movement, and financial, leading, lagging and long-term strategic definitions with a business selector and month, quarter and calendar-year-to-date reporting periods. Formula and source details explain unavailable figures. The metrics screen keeps a measured zero distinct from a missing source or dates. The frontend and API are under review. Release the API before the screen.

The live operations and directory screens use a shared Material Symbols directive for labeled actions, search and filters, the project map link, and ledger direction and review states. Icons supplement the visible labels and are hidden from assistive technology. Transaction arrows follow the Home Dashboard convention, and the context badges distinguish pending, partial and complete records.

The signed-in workspace provides quiet browser-generated feedback for navigation and tab switches and for icon actions. Sound starts on user interaction, and the header toggle persists the preference in the current browser. Disabled controls and reselecting the active tab are silent.

The Playwright sound regression verifies the rendered tab selection before simulating reselection. The first tone can start while Angular is still updating the tab's accessible state.

The live UI decluttering pass is implemented locally in the designated frontend checkout. The shared workspace groups navigation into Workspace, Business and Activity, uses a single mobile More drawer, and retains all existing shortcuts and account controls. The Home dashboard groups the three financial totals together, presents attention items once, and consolidates directory counts. Cash-flow dates use their stored India business dates. Shared ledger, workforce, vendor, event and review sections use a consistent tab/toolbar, compact actions and labeled responsive record rows on narrow screens so amounts, context and actions stay in view. Client and project entries open dedicated focused panels for editing, details and deletion; the existing fields and CRUD paths are retained. Sign-in uses only supported email/password inputs and recovery; nonfunctional phone/remember controls and obsolete role/promo text were removed. The original unconnected Stitch preview fixtures are preserved for design-regression testing. Release remains pending.

| Module | Core functionality |
|---|---|
| Login and settings | Supabase Auth, role-aware navigation, secure session handling |
| Home | Today's cash flow, active clients/projects/workforce, outstanding attention items, recent events |
| Business Metrics | North Stars, reported cash movement, on-time rates and business metric definitions |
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

`GET /dashboard/metrics?period=month|quarter|year` supplies the Business Metrics screen with membership-scoped formulas, source requirements, value states, India-local period bounds and the supported calculations. The period ends on the current India business date. The existing dashboard contract stays compatible.

### Daily voice standups

The owner selected Sarvam managed Voice Agents, a Sarvam-rented calling number, 09:00 and 21:00 India-time schedules, and Telugu with switching to English or Hindi. The scheduler runs within the existing FastAPI lifespan and is disabled by default. It claims a unique daily slot in `mg_private.voice_standup_calls` before sending the outbound request. The private table adds one operational table to the 27 public application tables. It stores minimal call metadata, question references, proposed answer counts, the three-day client-check state and the agenda summary.

- Morning: ask by name about every active worker's planned site visits and the business owner's day plan. Supply current assignments and engagements as possible sites for confirmation, plus active projects and due reminders.
- Evening: ask about every active project's status and outstanding work, the work completed that day and the responsible workers. Supply all of the business's recorded transactions for the India business date in `briefing.today_transactions`, including exact amount, date/time, direction, counterparty, payment method, recorded reason and known category/project/client/workforce/vendor context. The same database query supplies daily spending, incoming total, receipts grouped by client and unknown direction/amount counts. Ask for missing applicable fields only. Known context and fully contextualized payments are used as background. Category requirements determine necessary entity links; a project derives its client. An absent reason is flagged when the description, original message and notes are all blank. A missing category requires purpose clarification before determining which entity links apply. Preserve up to five pending questions whose target is still missing, prioritizing today's transactions and skipping proposed voice answers already recorded. Call-local transaction positions associate numbered questions with the daily rows without transmitting ledger or entity IDs as structured fields. Other missing details are captured in financial notes for review. Ask about any additional unrecorded expenses or client payments; include site attendance and events for context. The morning briefing excludes transaction data.
- Every three days: ask about new client onboarding during the evening call. Start with the first evening and repeat three India calendar days after the last explicitly answered check. An unanswered or missed check remains due on the next evening. Record explicit no-new-client answers; use recent client records for context. The cadence is persisted in call records across restarts.

The authenticated Sarvam instant-outbound callback uses a per-call HMAC token in provider-echoed metadata, validates the app and attempt correlation, and processes terminal outcomes idempotently. Ambiguous request failures do not automatically redial. A delayed callback can finalize an uncertain attempt. The deployed structured-update extension additionally validates Aarti's `structured_updates` array after explicit owner identity confirmation and per-action confirmation. It resolves canonical names, codes, localities and verified aliases within the calling business. It uses the existing public tables and saves result references and review reasons privately with the call. Confirmed updates are applied within database savepoints, and replays do not create duplicate records. Legacy free-text answers continue to populate proposed answers in pending questions for browser review.

| Confirmed answer | Business records |
|---|---|
| Planned worker site visit or work | `events`, `event_participants`, linked project and client when resolved |
| Owner meeting or day plan | `events`, linked project/client where applicable |
| Work completed and responsible workers | `events`, `event_participants`; `workforce_attendance` for explicitly confirmed actual attendance |
| Project progress, remaining work or explicitly changed lifecycle stage | `projects`; append dated progress notes; `project_milestones` for named milestones |
| Explicit worker assignment | `project_assignments` |
| Missing context for an identified payment | `transactions_live`, matching pending `ai_clarifications` when resolved |
| Confirmed, unrecorded expense or receipt | `transactions_live` |
| Confirmed onboarded client and newly identified project with code | `clients`, `projects`; quotation discussions as events |
| Confirmed follow-up and due date | `reminders` |

Call-time transaction references and structured results are private JSONB columns added by `20261222134242_voice_structured_updates.sql`. Voice-driven changes are audited with the call ID and a `voice_agent` source, and resolved voice questions allow a null human resolver with that resolution source. Unknown site or workforce names are preserved in event descriptions with review reasons, while matched participants retain their existing workforce IDs. A missing event time is stored on the specified India date and marked as unspecified in the description. The additive events API participant summary supports the Angular participant display.

The Angular Needs Context screen includes the Voice standups history and displays proposed spoken answers in Pending questions. The deployed structured callback adds a readable saved-record and review summary to the history, and the Events screen displays workforce participant tags. Setup, the Aarti persona's Telugu greeting and phased conversation prompt, input/output variables and environment configuration are documented in [the voice integration runbook](app/modules/voice/README.md). The prompt includes identity and permission checks, one-question-at-a-time conversation, date and amount confirmation, the existing slot-specific agenda, and graceful closing through the built-in End call action. Draft version 5 carries the structured extraction contract. The backend and migration are deployed, and the frontend participant PR has merged. Remaining work is secure lookup credential binding, publishing the draft, selecting its committed version in Azure, and hosted runtime verification. The scheduler operates within a 30-minute window after each scheduled time and requires a continuously running backend. The local implementation adds an authenticated same-day manual slot trigger and two confirmed action buttons in Needs Context ? Voice standups. Both paths share the existing one-call-per-business/date/slot claim, callback correlation and duplicate protection. An already claimed slot returns 409. Provider credentials and destination remain server-side. The next scheduled call and structured callback remain to be verified.

For each payment-related question, Aarti states the individual recorded INR amount in literal digits, including paise where present, and speaks the full amount naturally. New expenses and client receipts require an exact amount and confirmation by readback. Approximate or unknown amounts remain uncertain until clarified; the owner may skip. Confirmed amounts are retained as digits in extracted answers. These rules are present in committed version 4, draft version 5 and the local voice runbook. Production speech and structured extraction behavior remain to be verified.

Hosted verification on 2026-12-22 found a connected morning call from the active Sarvam campaign using Aarti version 4. The campaign had no webhook, and its `briefing` and `business_date` inputs were empty. Sarvam retained the extracted standup summary and agenda answers. The production `mg_private.voice_standup_calls` table did not exist and no business-scoped clarification voice answers were recorded that day. The extracted `owner_confirmed` value was no despite a completed standup outcome; that discrepancy must be reviewed before importing the reported answers. End-to-end saving and backend-supplied daily context remain pending. Coordinate a single scheduled dialing path before enabling the backend scheduler.

During the integration follow-up on the same date, the existing tested migration was applied to production and its private table, migration history and denied browser-role privileges were verified. The historical morning standup was recovered into call history as reported information requiring review, with the missing explicit identity confirmation disclosed in its summary. The actual Telugu transcript established that the earlier greeting asked availability before identity; the extraction flag was accurate. Aarti version 4 is now committed with an explicit identity-first greeting, separate permission question, exact numeric payment and missing-context rules restored. Synthetic text checks verified the identity, permission and wrong-recipient paths. The hosted `/health`, `/ready`, voice history and authenticated callbacks were verified for route presence and authorization behavior. The existing independently scheduled morning and evening campaigns require transition to the backend scheduler after complete configuration; until then they lack the backend-supplied briefing and instant-outbound callback correlation.

The `lookup_project_site` Sarvam during-conversation tool calls `POST /api/v1/voice/tools/project-lookup` with a site name, locality, project code or client name. Its separate `VOICE_PROJECT_LOOKUP_KEY` grants only the lookup scoped to the server-configured voice business. The read-only query joins active projects and their clients, considers verified aliases, and returns up to five matches with ambiguity and overflow signals. The agent reads the canonical client/project details back to the owner and confirms the association. Missing matches prompt the owner for identifying information, captured as proposed context for onboarding. Inspection of draft version 5 found that no actual custom lookup tool had been attached. The tool is now attached in draft 5 and the existing backend credential is securely stored in Sarvam as Mahendra OS Voice Lookup. The provider requires the owner to select that credential in the tool's Auth configuration using API key header `X-Voice-Lookup-Key`; this binding, agent publication and live testing remain pending.

The owner requires any vague or ambiguous report to be checked against current records and clarified before the end of the call. The deployed extension of the same lookup endpoint accepts `workforce: NAME`, `client: NAME` and `vendor: NAME`, searches business-scoped active canonical names and verified aliases, and returns distinguishing specialization/type or city, verified aliases and a human-readable qualified reference without exposing IDs or contact details. The structured callback accepts these references only if uniquely matched within the business. The project search still returns the project and client together for explicit readback. Aarti's draft instructs her to track unresolved identity, work, payment and date questions, clarify dependencies immediately, and revisit other uncertainties before closing. Explicitly skipped or unresolved questions are retained in the `unresolved_details` output and call history for review. The agent must not guess an association or invent missing facts. Its use by Aarti requires secure tool binding and publication of draft version 5.

On 2026-12-22 the evening slot initially had no database claim or Sarvam attempt. Both legacy campaigns remained paused. After read-only hosted health and readiness probes, the existing backend scheduler claimed the evening slot at 21:28:34 IST and submitted an outbound attempt using version 4. The callback completed at 21:29:18 IST with connected status, a duration of approximately 33 seconds, a persisted summary and zero captured question answers. This confirms scheduler activation, submission credentials and callback persistence. Azure application inactivity is the leading explanation for the delay, but the actual Always On setting and platform logs remain unverified because Azure CLI authentication is unavailable. Enable and verify Always On to keep the in-process scheduler continuously running. Keep the legacy campaigns paused to prevent duplicate calls.

On 2026-12-23 the production backend had been upgraded to the structured-update build before the corresponding database migration was applied. No morning call record existed, and production Postgres logs counted 54 errors for the absent `transaction_refs` column during the 09:00–09:30 IST scheduling window. The callback preparation transaction rolled back before Sarvam submission. Both `transaction_refs` and `structured_results` were absent. Following owner authorization, the production migration runner applied only `20261222134242_voice_structured_updates.sql`. Verified migration history, both required JSONB columns, the validated resolution constraint, call-specific audit attribution, private call-table grants and both retained December 22 call records. Hosted health and readiness returned 200. The schema mismatch is fixed; actual dispatch and callback at the next scheduled call remain to be verified. The December 23 evening slot initially had no claim or provider attempt. Hosted health/readiness probes returned 200 and awakened the existing scheduler, which submitted at 21:14:50 IST and recorded connected at 21:15:47 IST. No summary was persisted. Azure CLI authentication was unavailable, so Always On remains unverified; the repeated wake-on-request behavior strongly suggests app idling.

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

The separate Sarvam Voice Agent **Mahendra Owner Interview** uses the private 15-page Business Discovery Questionnaire as its checklist and the one-page Final Database Decisions as background. The owner uses Test Agent → Voice at the PC. Committed version 2 starts in Telugu, supports English and Hindi, and asks for identity, consent to saving answers, and confirmation that this is the real interview. Sarvam extracts individual answers, open questions and the next field after a session. For a continuation, the operator can supply the previous `resume_from` as `resume_checkpoint`. The questionnaire has 14 numbered sections plus opening questions and repeatable records.

The owner prefers manual saving. After each PC interview, open Sarvam Monitor → Agent Analytics → Call Logs, select Mahendra Owner Interview, show test agent calls, and download the CSV. Check the session's extracted interview answers and unresolved questions before using the saved file for a reviewed import via the business-scoped APIs. The standalone local exporter `scripts/export_owner_interview.py` remains available for an on-demand JSON export. The local polling process is stopped.

The owner confirmed that the first supplied browser-session transcript was actual Interview 1. The per-interaction CSV contains dialogue and timestamps, and the extracted agent variables are available separately through Sarvam analytics. The interview reached Section 08 with partial field coverage and several unwanted English switches. Its answer variable contained 30 entries serialized as a Python-style list with single quotes, despite requesting JSON. Its open-questions variable was empty even though further questions were needed. A private JSON review copy was prepared alongside the transcript. Interview 2 will be conducted manually by the owner using a separate remaining-questions Word workbook in Downloads. It carries forward known records for reference, targets missing fields and ambiguous identities, and covers the sections Interview 1 did not reach. Review confirmed answers and reconcile against the existing ledger before database entry.

On 20 December 2026, the owner explicitly authorized the Interview 1 production import and confirmed that the existing matching employee is the same person, the two same-named contractors are distinct, and the previously uncertain paid-up project is complete. The owner approved temporary internal project codes. The production business now has six clients, six projects (three in progress and three reported completed and fully settled), four employees, four contractors, three vendors and one owner-discovery event from this interview. The six project labels are descriptive and their unique `TEMP-INT1-001` through `TEMP-INT1-006` codes require replacement with the owner's actual codes. Completed and settled projects were recorded as inactive; client directory status uses the active default pending confirmation. Payment percentages and progress are retained as reported notes until exact amounts can be reconciled. The verified private import JSON is in Downloads. The follow-up interview must collect outstanding contact details, exact project codes and values, remaining people and suppliers, actual assignments, agreements and classification rules.

- The 20 December 2026 read-only review found that the business ledger had no client, project or workforce links and no entries marked as incoming payments. Use completed project stages to identify clients with past work. The client directory status alone does not establish this. Historical payment notes provide candidate names, trades, site codes and localities for the manual interview. Confirm the client, site, lifecycle stage and possible overlap with existing temporary codes before creating records or aliases. Keep similar spellings separate until confirmed.

A historical mention of a person does not establish employment status, a site assignment, attendance or whether a payment was contractual. Do not seed inferred identities as verified production records. Prefer a separate discovery worksheet/report rather than committing real financial details or personal contact information to the repository.

## 16. Future plans — explicitly outside current scope

### Voice agent extensions

The standup implementation and approved, locally implemented structured writes are described in Section 11. Further extensions may include additional business workflows where concrete schema and confirmation requirements have been established. Sarvam-side retention, speech extraction accuracy and recording settings require continued review.

### Power BI

Connect Power BI to PostgreSQL through a dedicated read-only reporting role and controlled reporting views. Planned deep analysis: cash flow trends, project profitability, expense categories, contractor dues, workforce utilization, vendor concentration, client/geographical growth and classification performance. Separate cash flow from actual accounting profit; reliable profitability requires complete cost/revenue allocation, historical reconciliation and handling of shared costs.

#### Business metric schema readiness

The 2026-12-27 production catalog review confirmed that the application has exact-decimal cash amounts and project values, typed project and milestone dates, dated attendance and assignments, and business-scoped relationships between the ledger, projects and clients. The application schemas inspected had no reporting views for the supplied metrics. This was a structure check. Production business records and reporting totals were outside its scope.

| Metric coverage | Existing support and missing inputs |
|---|---|
| Operating cash flow | Populate and reconcile dated `transactions_live` amounts and directions across business accounts and cash. Use the existing categories with an approved operating, investing, financing and transfer mapping. The current dashboard totals recorded inflows and outflows by direction. |
| Milestone completion and project delivery | Milestone due dates and completion timestamps support on-time reporting when completion is recorded as it happens. The deployed trigger records the time the milestone is marked complete and clears it on reopen, so historical imports need a path for actual completion dates. Project stage and expected/actual end dates support delivery reporting if the expected end date retains the committed deadline. Revised deadlines and estimated-versus-actual duration need a preserved plan and separate actual start when applicable. |
| Project value, repeat purchases and referrals | `projects.final_value` and `client_id` support one finalized contract per project if that business rule holds. Period reporting and multiple contracts need a stable contract ID and finalized date. Repeat rate needs a complete purchase history and a qualifying purchase rule. `clients.source` can capture referrals. Period-based referrals and CAC need a verified first-purchase or acquisition date. |
| Revenue, profitability and project costs | Company revenue, revenue growth and concentration, gross/net profit and margins, annual net profit, site profit/cost, project margin, cost overrun and profitable projects delivered on time require dated recognized revenue and incurred costs with project/client attribution and GST treatment. Net profit also needs overhead, other income/expenses and income taxes. Include material, labour, contractor, transport and other costs. For cost overrun preserve the original cost budget. For expected profit use estimated revenue and a distinct forecast cost. Define rework as a structured cost classification. The ledger holds one project per cash movement. Shared payments or costs need reconciled allocations, and site metrics assume one project represents one site unless a separate site identifier is introduced. |
| Receivables and collections | Capture issued invoices, installment due dates where applicable, credit adjustments and dated applications of receipts to invoices or installments. Outstanding balances, collection efficiency and overdue rates need an as-of date and agreed due cohort. `documents` holds file metadata. |
| Leads and acquisition | Track each lead or opportunity, qualification date and rule, conversion outcome/date and client/project link, expected value and probability with a reporting date. CAC also needs acquisition-tagged expenses and a new-customer cohort. |
| Workforce and capacity | Attendance can supply worked hours from closed sessions and breaks. Utilization needs productive hours and scheduled available hours. Revenue per employee needs period-average FTE from effective-dated employment and contracted hours. Capacity utilization needs dated assigned and available capacity in the same unit and resource pool. |
| Satisfaction, capital and strategic metrics | Record survey responses and the satisfaction threshold for CSAT. ROIC needs operating profit, applicable tax and opening/closing or periodic invested capital. CLV and CLV-to-CAC need customer-linked project gross profit, repeat purchase history, a lifetime-project estimate, retention/servicing costs and comparable acquisition costs. Founder dependency needs a record of key decisions and whether founder involvement was required. |

For the three North Star metrics, use reconciled categorized cash entries for operating cash flow, an accounting source for annual net profit, and completed projects with a preserved committed date plus recognized revenue and attributable incurred costs for profitable on-time delivery. Retain `public.transactions_live` as the single cash ledger. Accounting, invoice and allocation records can come from an approved upstream source or a future schema design. The semantic layer should record each metric's grain, source, period and timezone, recognition and due-date rules, GST amounts and recoverability, shared-cost allocation, exclusions, missing values and zero-denominator handling. Keep gross cash amounts available for cash reporting and exclude GST from recognized revenue and recoverable GST from project costs.

The local metric catalog defines all supplied measures and computes on-time milestone and delivery rates using current recorded dates. The milestone denominator counts noncancelled milestones due in the period, including unfinished ones. The delivery denominator uses completed projects with an actual end date in the period, withholds the rate when a cohort record lacks its expected date, and discloses completed projects with no actual end date. Both rates return no value for an empty cohort. A separate recorded cash movement figure sums dated, usable money in and money out before operating classification. The North Stars and measures that need further source data, confirmed period or qualification rules, or an approved cash category mapping retain an unavailable state.

### Sellbird outreach evaluation

A proposed standalone trial would use Sellbird to identify architects, construction contractors and real estate developers in one service area and review candidates for installation partnerships. The owner explicitly excluded interior design studios from prospecting. Keep early prospects in Sellbird. If a prospect becomes a client, the owner can use the existing client form and record Sellbird as the source. Local coverage and contact quality still need a field trial. Sellbird documents mailbox setup in its own dashboard under Set up > Inboxes > Add inbox. Provider credentials belong in the standalone Sellbird installation.

The proposed customer-acquisition plan starts with architect, builder, developer and construction-contractor partnerships in Hyderabad, offering glass, aluminium, UPVC and other confirmed installation services. A second route is homeowner enquiries through a public contact form whose notification emails Sellbird can process. Public buyer-intent mentions can also be evaluated where supported sources have local coverage. Review a small set of qualified companies and drafts, use verified business contact addresses, and track positive replies, quotation requests, site visits and won projects. The proposed pilot and its service offer require owner review before launch.

The owner's existing 13-page business portfolio is the offline source for Sellbird's product knowledge and presentation of services. The portfolio describes the business's establishment and location, residential and commercial interiors, renovations, custom furniture, lighting, project management and its project-delivery workflow. The PDF's reported historical work and team figures and individual project associations require current owner confirmation before external citation. Sellbird can offer to share the original portfolio on request, with attachment or external sharing reviewed by the owner.

The owner approved local configuration and chose an existing Gmail account. The standalone checkout is at `D:/sellbird`, with an ignored business configuration and one-email review workflow. Its loopback dashboard is available on port 5555. The owner requested a native Windows adaptation for Codex, so the local clone adds Windows credential DACL checks and process job containment while retaining the pinned CLI version and upstream isolation attestations. The owner completed the dedicated ChatGPT sign-in, the live preflight passed and the Writer produced a synthetic-prospect draft using the actual subscription. The owner-designated Gmail mailbox is authorized and its identity was independently verified through the Gmail profile API. Its testing-mode OAuth grant expires after seven days, so renewal or an appropriate longer-term Google authorization setup is needed. The owner started the worker, whose initial four cycles produced no prospects before overnight quiet hours. A reviewed pilot of 20 public business inboxes was added to Sellbird on 21 December. All individual mailbox deliverability checks remain pending and the worker's configured daily threshold pauses further prospecting until verification improves. A dedicated search API is needed for reliable automated discovery. The local query-generation correction covers every current target industry within the query budget, pending worker restart. The existing outgoing mode requires manual approval. On 23 December, a fresh check returned 21 total prospect records, including the 20 pilot company inboxes and one separate form record. Free published-address verification returned 19 inconclusive results and one invalid result (mail-domain failure). None is eligible for the existing Writer; a dedicated verifier or a confirmed alternative contact route is needed. Prepared 20 local review drafts outside the application and retained the existing approval workflow.

### Justdial lead generation

The owner clarified that the offer under consideration is Justdial Ads' paid Premium Plan for incoming project enquiries. The checkout advertises guaranteed leads. The public ads page describes a monthly lead count and a one-year minimum term, but the screenshot does not establish the count, categories, service areas, sharing rules or early cancellation terms applicable to this quote. Confirm these in the order before purchase. [Justdial Ads and plan FAQs](https://www.justdial.com/Advertise?source=77)

The owner selected both Hyderabad trade-partner discovery and incoming project enquiries. Review architects, builders/developers and construction contractors individually. Use a company's own website to check its work and public business contact before proposing it for Sellbird. A directory listing alone gives no evidence of an open requirement. Interior design studios remain excluded. Sellbird already filters directory domains when identifying a company's own website.

For inbound enquiries, use Mahendra Interiors' own Justdial business profile for glass, aluminium, uPVC window, carpentry and renovation work. The owner listing and account configuration have not been verified. Justdial documents free profile creation with mobile verification and describes lead notifications under its ads offering. Record Justdial as the originating source if an enquiry becomes a client. [Justdial business listing](https://www.justdial.com/Free-Listing)

### Other possible enhancements

Quotations/invoices, payment schedules, procurement/material tracking, multi-entity transaction allocations, formal classification evaluation/history, inventory and advanced automation. These are deferred; do not create speculative tables or features unless requested and justified by confirmed business requirements.

## 17. Open decisions and known risks

- Existing Azure deployment and repository code have not yet been validated against the current workflow.
- Test environment hosting, cost, CI/CD and database migration tooling must be finalized after inspecting the actual repository and infrastructure.
- Current production RLS/grants and historical database quality must be rechecked. Fix permissions safely without breaking Apple Shortcuts.
- Configure actual business category names, directions and required links during onboarding. The schema ships without seeded financial classifications.
- Verify existing receipt timestamp timezone, amount semantics, direction, payment identifiers, and original OCR confidence usage.
- Split payments and allocation rules are deferred.
- Validate the locally implemented voice confirmation and call-linked audit strategy in production after coordinated release. Define provenance and reliable async retry behavior for other automatic classification workflows.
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

### 2026-12-16 — Create the Mahendra Interiors promotional film

- **Decision and files.** Confirmed text access to the 13-page portfolio and used its business details for a vertical advertisement. The owner excluded portfolio images. Created `output/Mahendra-Interiors-Room-to-Gather.mp4` with six new AI design concepts, an animated monogram, architectural transitions and an original stereo score. The closing card identifies the concepts and gives the portfolio's consultation number. Updated Section 1 and this log in `context.md`.
- **Local validation.** Inspected rendered samples including the title, room labels, transitions and end card. Reduced audio gain after checking the initial encode. FFmpeg decoded all 780 frames of the final 26-second 1080 × 1920 H.264 file at 30 fps with stereo AAC, measuring −14.7 LUFS integrated and −1.3 dB true peak. Application tests were outside this media task.
- **Impact.** Local delivery only. No publication, deployment, application, database or API changes. The contact number was transcribed from the portfolio and its current availability was not independently verified.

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

### 2026-12-17 — Stabilize the workspace sound test

- **Investigation and change.** Frontend `main` CI recorded two tab tones when the test pressed Enter immediately after detecting the Categories switch tone. The audio listener runs before Angular renders the selected state. `tests/operations.spec.ts` now verifies that Categories starts unselected and waits for `aria-pressed="true"` before testing silent keyboard reselection. Updated Section 10 and this log in `context.md`.
- **Validation and impact.** Local `npm test` passed all 24 Playwright tests on Node 24 and Microsoft Edge. The workspace sound test also passed 16 consecutive runs. The correction changes test synchronization only. No application, API, database or deployment changes.

### 2026-12-17 — Open the frontend sound-test PR

- **Review.** Opened [frontend PR #4](https://github.com/AshruthKadira/MG-OS-FRONTEND/pull/4) against `main` with the test timing fix in `tests/operations.spec.ts` at commit `8c7296d`. The PR describes the failure and local validation. The staged diff passed the Git whitespace check. Updated this log in `context.md`. Hosted verification is tracked in the PR checks.

### 2026-12-17 — Review the Laya onboarding architecture

- **Source review.** The current backend reconciles missing fields from `mg_private.ledger_question_jobs` into `ai_clarifications`. Angular uses `suggested_value` to prefill a pending question's confirmation editor. PostgreSQL validates tenant relationships and category rules, derives the project client and computes ledger completeness. The source has no Laya adapter or inference runner. Reviewed the ledger and clarification migrations, the worker and manual resolution code, the Angular review form, the existing ledger test and the upstream Laya model documentation.
- **Proposal and impact.** Updated Section 9 and this log in `context.md`. Start with a category-only, review-only pilot. Use an outbound laptop worker on the existing FastAPI backend and keep inference job state separate from missing-field reconciliation and ledger completeness. Confirm the installed laptop API and checkpoint, benchmark it on new synthetic and owner-labelled examples, and prove retry and receipt-contract behavior in the local stack before enabling any live work. No implementation, production, API, schema, classification queue or deployment changes. Application tests were outside this architecture review.

### 2026-12-17 — Plan private Laya access between laptops

- **Setup plan.** Updated Section 9 and this log in `context.md`. Reviewed the official Tailscale installation, Serve, HTTPS and access-control documentation. Use the Lubuntu host as the HTTPS proxy and the second laptop as a tailnet client. Confirm the local Laya HTTP listener before proxying it and verify from the second laptop using the exact URL printed by Serve.
- **Verification and impact.** The available Windows session has no Tailscale CLI or service and runs without administrative elevation. The Lubuntu host and tailnet administration are outside this session. Installation, device enrollment, listener detection and end-to-end verification remain pending on those devices. No application source, remote configuration, production infrastructure, API or database changes.

### 2026-12-17 — Correct the Apple Shortcuts receipt direction

- **Investigation and implementation.** The owner confirmed all Shortcuts receipts are expenses. Read-only production grouping found six new Shortcuts rows with a null direction, and the 2,758 previously assigned receipts recorded as money out. `routes.py` now assigns `money_out` during the business-owned receipt insert. The existing ledger trigger computes `partial` until classification is complete. The legacy response fields and legacy-table path without business ownership are preserved.
- **Production correction.** Updated the six confirmed, unverified and uncategorized Shortcuts rows within the reviewed business and receipt ID range to `money_out`. Verified all six have the intended direction and none were marked verified. All six already had missing-context jobs. The correction did not update the historical receipt batch or its queue entries. No schema changes.
- **Validation and impact.** Updated the existing receipt integration regression in `tests/test_directories.py` to check the stored direction, legacy response compatibility and the dashboard spent/received totals. The focused regression and all 37 backend tests passed against disposable local PostgreSQL, including the legacy receipt upload/response tests. A FastAPI deprecation warning remains for the existing HTTP 413 status constant. The Git whitespace check passed. Updated Section 8 and this log in `context.md`. The backend source correction remains local pending release.

### 2026-12-17 — Implement Sarvam morning and evening voice standups

- **Decisions.** The owner selected daily calls at 09:00 and 21:00 IST, Telugu with English and Hindi switching, and a number rented through Sarvam. Use the managed Voice Agents instant outbound API and opt-in backend scheduling. No automatic authoritative business writes from extracted speech; preserve the existing reviewed clarification workflow.
- **Backend files.** Added `app/integrations/sarvam_voice.py`, `app/modules/voice/settings.py`, `worker.py`, `router.py` and the integration `README.md`. Added `supabase/migrations/20261217154237_voice_standup_calls.sql` using the Supabase CLI. Updated `main.py` and `app/modules/clarifications/router.py`, and added integration regressions to `tests/test_directories.py`. The migration adds one private operational table with unique business/date/slot, with browser roles denied access. New API routes expose business-scoped call history and receive authenticated provider results. Existing receipt API contract is unaffected.
- **Frontend files.** Updated `src/app/shared/operation-forms.ts`, `src/app/shared/operations-screen.ts` and `tests/operations.spec.ts` in the canonical Angular repository. The existing Needs Context workspace can display voice call summaries and proposed answers.
- **Validation and remaining work.** All 39 backend tests passed with simulated Sarvam responses and disposable PostgreSQL, including the voice slot/callback/review tests and existing receipt contract coverage. The Angular production build and all 25 browser tests passed, including voice history and pending-answer prefill. Updated Sections 2, 3, 4, 11 and 16 and this log. No live calls, number rental, production migrations, secrets or deployment changes. Hosted setup needs a published agent, confirmed owner number, telephony connection, workspace key, callback secret and an enabled always-running backend.

### 2026-12-17 — Refine the daily owner voice agendas

- **Owner decisions.** Morning covers every worker's planned site visits and the owner's day plan. Evening covers existing project status and outstanding work, completed tasks and responsible workers, transaction context questions, daily spending and client receipts. Ask about new client onboarding every three days.
- **Implementation.** Added `app/modules/voice/agenda.py` to load the full active worker and project rosters, assignments and milestones, India-day ledger totals and client receipt groups. Updated `worker.py` to use the slot-specific briefing and `router.py` to capture named agenda outputs and persist the answered client check. Extended the still-unreleased voice migration's private call record with client-check state. Updated the Sarvam prompt and variables in the voice `README.md`; updated Angular `src/app/shared/operations-screen.html` so the call summary preserves section line breaks. The new-client check happens on the evening call and is due three calendar days after the last answer; missed checks carry forward. Voice reports remain proposed information for review and do not create authoritative project, client, workforce or payment records.
- **Validation and impact.** Updated `tests/test_directories.py` to verify seven active workers and projects are included, an assigned site is present, the agendas differ, recorded expenses and receipts are accurate, and the three-day check retries after a missed call. All 39 backend tests passed against disposable PostgreSQL and all 25 Angular browser tests passed. Updated Section 11 and this log in `context.md`. No production migration, actual speech call, API contract change to receipt ingestion or deployment. The revised Sarvam prompt and output variables still need configuration on the live agent.

### 2026-12-17 — Adapt the supplied Sarvam conversation template

- **Interpretation and change.** Treated the supplied appointment-assistant prompt as a formatting and conversation-style reference for the existing Mahendra owner standup. Updated the voice integration `README.md` with the Aarti persona, a separate Telugu greeting, and a copyable structured prompt covering identity, morning/evening phases, the three-day client check, short turns, data capture, date resolution, consent, interruption and close. Preserved the previously approved agendas and exact backend input/output variable names. The instructions reference Sarvam's built-in End call action and variable picker.
- **Validation and impact.** Reviewed the agenda builder, outbound payload, callback mapping and current Sarvam documentation. Updated Section 11 and this log. Documentation only; no application, schema, production, deployment or call changes. Live conversation behavior has yet to be tested in the Sarvam playground.

### 2026-12-17 — Add live site and client verification to voice conversations

- **Owner decision and production observation.** During a call, the agent should resolve a mentioned site against the active business projects and confirm the corresponding client and project details with the owner. Read-only production counts found zero clients and projects for the configured business at this check. Site verification requires completed onboarding or collecting the missing details during the call.
- **Implementation.** Added `app/modules/voice/project_lookup.py`, registered the router in `main.py`, updated the Sarvam configuration and conversation instructions in `app/modules/voice/README.md`, and added coverage in `tests/test_directories.py`. The read-only API uses a dedicated secret bound to `VOICE_BUSINESS_ID`, accepts a literal site search, matches current project/client names and verified aliases, and returns minimal relevant details with ambiguity and match-limit indicators. The agent can verify assignments and capture unrecorded client/project details for review. No schema or receipt API change.
- **Validation and remaining work.** All 40 backend tests passed against disposable PostgreSQL, including exact and ambiguous matches, verified aliases, missing matches, inactive and foreign project exclusion, and missing/invalid credentials. Verified the current production backend origin from the public frontend configuration. Updated Section 11 and this log in `context.md`. No production writes, deployment, live provider tool configuration or calls. The production directories and credentials still need provisioning.

### 2026-12-17 — Connect Sarvam Voice Agents MCP

- **Setup and validation.** Registered the official remote Sarvam Voice Agents MCP endpoint in the local Codex user configuration and completed browser-based OAuth authentication. The configured server reports enabled and authenticated. Verified tool discovery and made a read-only agent list request through the Codex app-server protocol. It returned the existing Aarti agent in draft status. Updated this log in `context.md`.
- **Impact.** Local MCP configuration and read-only verification only. No agent draft, credentials in source control, production settings, application code, database, published version or dialing changes.

### 2026-12-17 — Review personal mobile number support for Aarti

- **Investigation.** Sarvam documents provisioned outbound numbers through its managed rental or connected telephony/SIP providers. An ordinary personal SIM is not a directly supported calling-number connection in that documented setup. Personal mobile numbers can be call destinations. Sarvam's current pricing page lists number rental at ₹59 per 30 days, with usage billed separately and taxes excluded. The previously selected rental option remains the proposed connection.
- **Impact.** Reviewed Sarvam's telephony, number management, rental and pricing documentation and updated this log. No purchase, number enrollment, call, settings, application code or database change.

### 2026-12-17 — Verify the remaining Sarvam integration work

- **Read-only status.** The frontend and backend voice changes remain local, with the last relevant suites passing 40 backend and 25 frontend tests. Sarvam MCP authenticated successfully. Aarti remains draft version 2; the required input/output variable names are present. The five sample appointment tools remain enabled and the project lookup tool has not been added. The workspace has zero telephony connections. The production call-history table is absent; the business has zero active clients, projects and transaction categories and one active workforce record at this check. The Azure OpenAPI inventory was unavailable during verification.
- **Remaining work.** Configure Aarti's live instructions and lookup tool, remove the example appointment tools, publish an agent version, complete telephony enrollment and establish the owner destination, apply the reviewed voice migration, merge and release the backend/frontend, and configure the Azure workspace and callback/lookup credentials. Populate the owner's verified directory data, verify question processing, rehearse the complete live call and callback with approval, then enable the scheduled worker on a continuously running backend. Updated this log only. No production or agent changes.

### 2026-12-19 — Set up the owner's questionnaire interview in Sarvam

- Created and committed a dedicated Sarvam Voice Agent and private knowledge base. Verified both supplied source documents were indexed, searched for a financial-position prompt, and checked the language, extraction and knowledge binding. Version 2 adds the owner's requested PC microphone flow. The existing Aarti agent was not edited.
- Added `scripts/export_owner_interview.py` and updated Section 15, the date and this log in `context.md`. The exporter keeps answers and unresolved fields by interaction and subject for later review, excludes practice or unconfirmed results and preserves reviewed sessions on repeat export. Created a private empty answers JSON in Downloads and started a local polling process. Production database, schema, receipt API and deployment impact: none.
- Validation included an authenticated empty browser-interactions report, local export and synthetic serialization, repeat export and review checks. No owner interview or live microphone test occurred. Remaining work is the owner's browser session, verification of Sarvam's real post-session output, and review and import of confirmed business data.

### 2026-12-19 — Use manual saving for the owner's interview

- Updated Section 15 and this log in `context.md` to record the owner's preference for manual saving. Stopped the dedicated local exporter and verified the process exited. Checked the single-agent CSV export and test-call filter against Sarvam's Call Logs documentation.
- Documentation and local process state only. No application, API or database changes. Application tests were outside this task. The owner's saved answers are needed before a reviewed database import.

### 2026-12-20 — Inspect the saved questionnaire interview

- Read the supplied single-session CSV containing 119 transcript turns and matched it to its Sarvam interaction. Confirmed 30 extracted entries and a vendor-discovery checkpoint in the provider analytics. Verified that the CSV itself does not contain the extracted variables, the extraction string is not strict JSON, and its empty outstanding-question list omits unasked questions. The transcript also records repeated requests to stay in Telugu and incomplete field coverage.
- Saved a separate private review JSON in Downloads with the 30 extracted entries, session reference, checkpoint, and review notes. Verified the JSON reads successfully and retains 30 entries. The file identifies the interview as unverified pending confirmation of whether it was practice or an actual owner session. Updated Section 15 and this log in `context.md`. No application, agent, database, API or deployment changes; application tests were outside this review. Further interviews and data review remain pending.

### 2026-12-20 — Prepare remaining questions for manual Interview 2

- The owner confirmed the supplied interaction was actual Interview 1 and requested a manual follow-up with only unanswered questions. Cross-checked the original 14-section discovery workbook, the transcript and extracted answers. Created a separate private Word copy in Downloads, retaining existing names and facts only where they clarify which details remain to be collected. It includes incomplete directory fields, candidate code and identity verification, actual assignments, vendor follow-ups, vocabulary, category rules, exact financial amounts, events, attendance, workflow and future requirements.
- Verified all original sections remain represented in the 54 grouped prompts and seven tables. Microsoft Word opened and paginated the workbook to 11 pages; rendered page images were inspected for content, clipping and table fit. Updated Section 15 and this log in `context.md`. The original workbook and Interview 1 evidence remain available. No Sarvam agent, API, schema, ledger or deployment changes; application tests were outside this document task. Manual responses, reconciliation and reviewed database entry remain pending.

### 2026-12-20 — Import confirmed Interview 1 directory data into production

- **Authorization and review.** Owner requested the production import and explicitly resolved the required-code, existing-employee identity, two same-named contractor, and completed-project uncertainties. Compared the transcript and extracted answers with current production table columns, constraints, profiles, audit triggers, aliases and directory rows. Prepared a private serialized import record in Downloads, outside Git. Temporary codes and descriptive project names are administrative placeholders; no historical code mappings or aliases were marked verified.
- **Production data.** Executed one atomic business-scoped data transaction with precondition checks against the reviewed directory state and deferred profile constraints. Created six clients, six projects, seven workforce members, three vendors and one interview event (23 primary records). Enriched the confirmed existing employee, populated the four contractor trade profiles, and let existing database triggers create the three new employee and four contractor profile rows and audit history. Three projects are in progress; three completed and fully settled projects are inactive. Preserved actual payment reports in notes and left unknown dates, contact details and monetary values unset. No ledger, transaction-category, engagement, assignment, attendance, alias, schema, API or deployment changes.
- **Verification.** Independently queried production after the transaction and matched all serialized fields of the 24 affected primary records. Verified six clients/projects, four employees and their profiles, four contractors and their profiles, three vendors, the interview event, and audit rows for each create/update. Business-owned receipt count remained 2,789 before and after; no ledger mutation was issued. Updated Section 15 and this log in `context.md`; no application code changed or tests were required for this data-only import. The remaining manual questionnaire and exact financial reconciliation are still needed.
- **Follow-up workbook.** Updated the private Interview 2 questionnaire in Downloads with the confirmed project completion, existing employee identity, distinct contractors and temporary project-code mapping. Removed the now-resolved identity and stage questions while retaining the missing identifying details and actual codes. Word still paginates to 11 pages; inspected rendered images of the two changed pages.

### 2026-12-20 — Filter the Projects directory by lifecycle stage

- **Decision and files.** Replaced the live Projects directory's Active/Inactive filter choices with In Progress and Completed, retaining All projects as an unfiltered reset. The selection reloads page one immediately. Updated `app/modules/directories/schemas.py`, `router.py`, and `repository.py` to expose and apply the optional, validated `project_stage` list filter before pagination. Existing status filters and the project editing lifecycle are preserved. Added a regression to `tests/test_directories.py`.
- **Frontend.** The existing `D:/frontend` checkout had local changes and was behind the current remote main. Created an isolated frontend worktree at `.local-dev/frontend-project-stage-filter` on local branch `codex/project-stage-filter` based on remote main commit `19c267a`. Updated `src/app/features/projects/{live.html,live.ts,project-api.ts}` and `tests/screens.spec.ts`. The filter sends `project_stage`; the new browser case checks exact options, immediate filtering, completed active records, and offset reset on selection.
- **Validation and impact.** All 41 backend tests passed against disposable loopback PostgreSQL, including tenant scoping, search/pagination and independent stage/status filtering. The existing receipt-size HTTP 413 deprecation warning remains. Angular production build and all 25 Playwright tests passed on Node 22.22.3 and Edge. Updated Section 10 and this log in `context.md`. No schema, ledger, production data, commit, push or deployment changes. Release the additive backend parameter before the frontend change once publishing is authorized.

### 2026-12-20 — Restrict the project filter change to the designated frontend checkout

- **Owner correction and implementation.** The owner requested changes only in `C:/Users/kadir/OneDrive/Desktop/Amruth/MG-OS-FRONTEND`. Reverted the preceding task's filter-only edits in the backend directory schema/router/repository and its new directory test, and restored the four filter files in the temporary frontend worktree. Preserved other pre-existing changes. In the designated frontend checkout, updated `src/app/features/projects/live.html`, `live.ts`, `project-api.ts` and `tests/screens.spec.ts`. The filter uses the returned lifecycle stage, reads bounded batches of the existing scoped API when filtered, and paginates matches with an accurate next-page state. No new backend parameter is needed.
- **Validation and impact.** Production Angular build and all 26 Playwright tests passed in the designated checkout, including the new sparse-results test across more than 100 source records, active completed records, reset, search and pagination. The other pre-existing voice and operations edits were retained. Updated Section 10 and this log in `context.md`. No new backend, database, API, commit, push or deployment changes. Backend tests were outside this frontend-only validation.

### 2026-12-20 — Assess historical workforce and project discovery

- **Investigation.** Used read-only, business-scoped production Supabase queries to verify the workforce roster, project stages and client relationships. Checked ledger coverage, missing dates and directions, directory links, aliases, assignments and repeated combinations of names, trades, codes and localities. Reviewed the directory repository, receipt direction handling and relevant tests. Updated Section 15 and this log in `context.md`.
- **Validation and limits.** Confirmed six distinct clients across six projects and three clients with completed work. Reconciled the ledger total with distinct row IDs and the code frequencies with a separate count of matching rows. A payment note can suggest a question but cannot establish a new identity, a role or completion. Owner review and code reconciliation remain pending. No application implementation, schema, API, production data, queue or deployment changes. Application tests were outside this investigation.

### 2026-12-20 — Review payment vocabulary using messages alone

- **Read-only investigation.** Reviewed the ledger category contract and related test coverage. Examined only the message column after business scoping in production Supabase. Reconciled grouped text counts with the nonblank total, checked recurring variants and examined overlapping purpose, trade and payment-stage terms. Common personal and general expense wording remains ambiguous. The owner still needs to define these terms and confirm which aliases are equivalent.
- **Impact.** Updated Section 7 and this log in `context.md`. No application implementation, API, schema, category, alias, ledger, queue or deployment changes. Validation used read-only SQL and aggregate cross-checks. Application tests were outside this vocabulary review.

### 2026-12-20 — Plan customer acquisition with Sellbird

- **Proposal.** Reviewed the current upstream documentation for company discovery, Codex-backed drafting, approval, inbound enquiries and public mentions. Recommended a focused trade-partner pilot and a separate inbound enquiry route for homeowners, with confirmed services and manual handoff of won clients to Mahendra OS. Updated Section 16 and this log in `context.md`.
- **Validation and impact.** Reviewed the existing client source field and upstream documentation. Local lead availability, deliverability and conversion performance remain untested. No campaign launch, contact, installation, application implementation, API, schema, data or deployment changes. Application tests were outside this planning task.

### 2026-12-20 — Configure Sellbird and adapt its Codex provider for Windows

- **Scope and decisions.** Cloned Sellbird at upstream revision `b9787e43dd06f75fb000b42aab8cd611fd93abb4` into the separate `D:/sellbird` checkout. Installed its isolated Python dependencies and exact supported Codex CLI (0.159.3) under the D drive after the first dependency install ran out of C-drive space. Configured the confirmed business services, local target industries, India time zone, Gmail, five-send daily ceiling, manual approval and a one-email pilot. Saved ignored `sellbird.local.yaml`, `skills/email_rules.md`, `.env` template and `data/mahendra-sellbird.ps1`. Created a separate private Codex login folder; no application or ledger credentials are copied to Sellbird.
- **Windows port.** In the standalone clone updated `sellbird/codex.py`, added `sellbird/windows_codex.py`, updated `pyproject.toml`, `requirements.txt`, `docs/codex.md`, `tests/test_codex_platform.py`, `tests/test_codex_cli_surface.py` and added `tests/test_windows_codex.py`. Use the native pinned executable, protected DACLs, private Windows home paths, credential owner and permission checks and kill-on-close Windows jobs. Retained the upstream route, model, tool and instruction attestations and access-only login snapshot.
- **Verification and remaining work.** The focused native Windows run against the actual pinned CLI and fake credentials passed 26 tests, skipped four POSIX-only tests and deselected six broader cases. The configuration loads and loopback dashboard responds with HTTP 200. The first free contractor discovery query returned HTTP 406. Sending is paused and the heartbeat was not started. The automatic interactive sign-in launch was blocked, so the owner must complete the separate login. Gmail Desktop OAuth credentials, mailbox connection, email verification, live model call and quality-checked lead discovery are pending. Updated Section 16 and this log in `context.md`. No Mahendra OS application, API, schema, production data, deployment or Git publishing changes.
- **Additional checks.** The second free discovery mirror returned invalid response content and neither query imported prospects. Restricted the new standalone checkout's inherited Windows ACL before storing any mailbox credential; checked the template and dashboard token and confirmed the dashboard still returns HTTP 200. The private login directory is still waiting for the owner's sign-in.

### 2026-12-20 — Verify the live Windows Sellbird login and draft

- Owner completed the dedicated ChatGPT login. The live pinned Codex CLI passed its route, account, tool, model and isolation preflight, then generated a usable introductory email through the real Sellbird Writer using a fictional prospect and disposable SQLite state. The no-website business profile worked. The initial draft logged two missing optional trained knowledge files, which were subsequently created manually from confirmed business service information at the ignored `D:/sellbird/skills/product_knowledge.md` and `competitive_intel.md` paths. No actual prospect was contacted.
- Gmail OAuth desktop-client credentials are still required. Asked the owner to download the OAuth client JSON for local import. No real prospect or draft was inserted into the Sellbird operating database, and sending remains paused. Updated Section 16 and this log in `context.md`. No Mahendra OS API, application source, schema, production data or deployment changes.

### 2026-12-20 — Select the Sellbird sender mailbox

- Updated the ignored standalone `D:/sellbird/sellbird.local.yaml` with the owner's designated Gmail address. Verified the loaded sender and Gmail provider, mandatory draft approval, and paused sending. Gmail connection test reported missing Desktop OAuth client credentials. Updated Section 16 and this log in `context.md`. Mailbox authorization and verification remain pending. No email sent, Mahendra OS application or database changes, or deployment.

### 2026-12-20 — Import the Gmail OAuth client and start authorization

- Located the owner-provided Desktop OAuth client JSON in Downloads, validated the installed-app structure and expected Google endpoints, and imported the client values into the private ignored `D:/sellbird/.env` file. Verified its restrictive Windows ACL and the loaded credential values without displaying them. Updated the ignored local launcher `D:/sellbird/data/mahendra-sellbird.ps1` so Gmail renewal checks the configured mailbox identity.
- Google opened its consent flow but the owner encountered the testing-mode restriction for an account outside the approved test-user list. The owner needs to add the designated mailbox in the OAuth project's Audience settings and retry. The callback listener is awaiting authorization at this check. No Google project permission or publishing changes were made. Sending remains paused. Updated this log in `context.md`; no Mahendra OS application, API, schema, production data or deployment changes.

### 2026-12-20 — Verify the connected Sellbird Gmail mailbox

- The owner added the configured mailbox as a testing user and enabled the Gmail API in the selected Google Cloud project. The first authorization attempt expired and a later token exchange succeeded but its profile request failed. After API enablement, the fresh OAuth consent flow succeeded, checked the returned mailbox identity against the configured sender and stored its refresh token in the private standalone workspace.
- Independently ran Sellbird's Gmail connection test and confirmed the expected mailbox. Verified restrictive Windows ACLs on the token file and the paused sending state. Google documents a seven-day lifetime for testing-mode Gmail authorization. Lead discovery quality and recipient verification remain open. Updated Section 16 and this log in `context.md`. No emails sent or Mahendra OS source, API, schema, production data or deployment changes.

### 2026-12-20 — Exclude interior design studios from Sellbird prospecting

- The owner excluded interior designers from the prospect audience. Updated the standalone ignored `D:/sellbird/sellbird.local.yaml` and `skills/{product_knowledge,competitive_intel,email_rules}.md` with architects, construction contractors and real estate developers as the target segments. Removed the interior-design industry and hiring signal and retained the trade installation offer. Verified the parsed configuration and three generated Hyderabad search queries. Sellbird has no companies or prospects to reconcile yet and sending is paused. Updated Section 16 and this log in `context.md`. No contacts, live search, Mahendra OS application, API, database or deployment changes.

### 2026-12-20 — Train Sellbird from the existing Mahendra Interiors portfolio

- Reviewed the original 13-page portfolio in Downloads by extracting text and rendering a contact sheet. Updated the standalone ignored `D:/sellbird/sellbird.local.yaml`, `skills/product_knowledge.md` and `skills/email_rules.md` with the portfolio-backed business description, relevant services and workflow. Kept the reported historical project, floor-area and workforce figures as owner-review background and identified the company's portfolio photographs without inventing individual project identities. The original PDF is preserved.
- Validated that the actual Sellbird configuration and rules load, target industries remain the approved segments, and sending remains paused. No communication, uploads, Mahendra OS application, API, schema, production data or deployment changes. Updated Section 16 and this log in `context.md`.

### 2026-12-20 — Open the standalone Sellbird dashboard

- Verified that the existing loopback dashboard returns HTTP 200 and opened its private unlock URL in the owner's browser without exposing the token. Background prospecting was not started. Updated this log in `context.md`. No application implementation, API, database, email or deployment changes.

### 2026-12-21 — Diagnose empty Sellbird discovery and seed the pilot contacts

- **Investigation.** The owner observed no contacts overnight. The running worker recorded four prospecting cycles from 20:13 to 20:59 IST on 20 December, all returning zero. The configured quiet hours run from 21:00 to 08:00 IST. Both prior free map queries failed, no search API or email verifier credentials were configured, and a direct Scout test returned Bing redirect domains instead of usable company websites. The simplified search test also found irrelevant underlying results. The saved search builder quoted the entire company-size description and allocated its three queries across only the first two industries.
- **Pilot.** Researched public official business sites and added 20 unique company records and linked general business inbox prospects through the standalone Sellbird state API. The selected segments are nine architecture firms, four construction contractors and seven real estate developers, with source URLs and fit notes. No invented individual names or addresses. Three have explicit vendor/contractor enquiry pages. The ignored `D:/sellbird/data/mahendra-pilot-prospects-2026-12-21.json` retains the reviewed evidence and mail-domain checks. Nineteen of 20 domains returned MX records. One returned no answer. All mailbox statuses remain unverified. Verified 20 new contacts, 20 company links and source URLs, zero campaigns and zero outbox items. The existing worker's unusable-prospect threshold now holds prospecting pending address checks.
- **Local code.** Updated standalone `sellbird/agents/scout.py` and added `tests/test_company_search_scope.py` to cover all three current industries, using direct geography and industry search terms without exact-match company-size prose. The focused regression passed. A restart is needed for the existing worker to load the change. Dedicated search and email verifier keys are still needed for reliable unattended work. Updated Section 16, the date and this log in `context.md`. No emails sent, production Mahendra OS data, application API, schema or deployment changes.

### 2026-12-21 — Select Justdial for trade partners and incoming enquiries

- The owner confirmed both uses in Hyderabad. Updated Section 16 and this log in `context.md`. Reviewed the standalone Sellbird discovery filters, the saved pilot list and the Mahendra OS client source field.
- Cross-checked two directory candidates against company-published evidence and the existing pilot file. A third candidate's partner page redirected to another brand, leaving the local vendor contact unresolved. Reviewed Justdial's free listing and advertising information and prepared business profile copy. An owner-confirmed listing or mobile verification is still needed to proceed with inbound setup.
- Documentation and public research only. No Sellbird import, outreach, account creation, paid campaign, API, schema, ledger or production change. Application tests were outside this documentation-only task.

### 2026-12-21 — Review the Justdial Premium lead offer

- Updated Section 16 and this log in `context.md` after the owner identified the paid checkout. Reviewed the supplied offer and Justdial's public Ads FAQ. The displayed monthly amount over twelve payments equals the discounted upfront total. The enquiry guarantee for the owner's categories, service areas and contract remains unverified.
- Evaluation only. No purchase, contact, campaign activation, database or API changes. No application tests were run.

### 2026-12-22 — Require exact payment amounts in Aarti's standups

- **Decision and files.** Updated `app/modules/voice/README.md` and Section 11 of `context.md`. Every payment question identifies the exact recorded INR amount when available, including paise. The agent asks for and confirms exact amounts of newly reported expenses and client receipts, and captures confirmed amounts as literal digits. The existing agenda already supplies exact recorded amounts and totals; no application, API, database or ledger changes were needed.
- **Sarvam configuration and validation.** Updated Aarti draft version 3 through the authenticated Sarvam MCP, editing the payment-related speaking rules, evening standup, pending questions, confirmation guardrails and the `spending_notes` and `client_receipts` extraction instructions. The dry run reported no validation errors. Read the draft back and verified all intended prompt edits, both output extraction instructions and preservation of all other variable properties. No version published, call placed or deployment changed. Spoken amount behavior has yet to be tested in the playground. Application tests were outside this prompt-only update.

### 2026-12-22 — Send the daily ledger context and ask only missing payment details

- **Decision and implementation.** Updated `app/modules/voice/agenda.py`, `app/modules/voice/README.md` and Section 11 of `context.md`. The evening briefing now sends the business-scoped day's complete transaction list and totals from one query. Exact numeric amounts are serialized as strings to preserve paise. The selected data includes recorded transaction context and canonical entity names, without structured ledger IDs, account identifiers, UTRs or phone numbers. Each record lists absent applicable fields and fields already answered through voice; pending questions are filtered to those with missing targets and connected to daily rows using local positions. Category requirements determine applicable links, and absence of a project-derived client does not create a duplicate question. Aarti skips already-known or answered details and captures additional confirmed information for review. The existing five numbered question mappings and callback review workflow are retained. No schema, public API or receipt ingestion changes.
- **Agent and validation.** Updated Aarti's Sarvam draft prompt, briefing description and financial extraction rules, verified the dry run and read the saved settings back. Extended `tests/test_directories.py` to cover the serialized evening payload, exact amounts, complete versus incomplete context, category-dependent links, date and business boundaries, missing amounts, previously answered questions and the empty daily ledger. The first full run passed the voice cases but lacked the Azure SDK in the default Python installation. Re-ran with the existing isolated Azure test dependencies on disposable loopback PostgreSQL: all 41 backend tests passed, with the existing HTTP 413 deprecation warning. No live call placed, agent version published, production migration, Git publishing or deployment changes; spoken runtime testing and release remain pending.

### 2026-12-22 — Inventory pending backend and frontend pull requests

- Compared both designated local checkouts with their GitHub main branch heads. Backend changes awaiting review include the Sarvam standup scheduler, operational migration, daily briefing, project lookup and callback, proposed clarification answers, and Apple Shortcuts money-out correction. Frontend changes include the Projects lifecycle filter and pagination, voice standup history and proposed answer prefill. The latest remote main commits are backend `adad88f` and frontend `19c267a`. Prior local validation is recorded above (41 backend tests and 26 frontend browser tests); no tests were rerun for this status check. Updated this log in `context.md` only. Git changes have not been published. The backend's untracked promotional film, interview exporter and environment example are outside these proposed application PRs and need separate scope review before inclusion.

### 2026-12-22 — Prepare the authorized backend and frontend pull requests

- Created `feat/aarti-standups` from backend `origin/main` and `feat/voice-review-and-project-filters` from the designated frontend `origin/main`, carrying over the reviewed local edits. Verified both repositories belong to AshruthKadira and the authenticated GitHub account has push access. The backend scope is `main.py`, `routes.py`, `app/modules/clarifications/router.py`, `app/integrations/sarvam_voice.py`, the six source/runbook files in `app/modules/voice/`, the voice migration, `tests/test_directories.py` and `context.md`. The frontend scope is the three changed Projects feature files, three changed shared operations files, and two browser test files. The local film, interview exporter and environment example are outside this release. All 41 backend tests passed again on disposable PostgreSQL, with the existing HTTP 413 deprecation warning. Production Angular build on Node 22.22.3 and all 26 Playwright tests passed. Both staged Git diff checks passed. Updated this log in `context.md`. Publishing review branches is authorized; production migration, live calls and merging are separately controlled by the owner.
- **Pull requests.** Opened [backend PR #5](https://github.com/AshruthKadira/MG_API-FAST_API-/pull/5) at `2a774a3` and [frontend PR #5](https://github.com/AshruthKadira/MG-OS-FRONTEND/pull/5) at `59b5f8a`. GitHub subsequently reported the backend PR merged externally and its CI tests successful. The frontend PR is open with its GitHub test job in progress. The backend PR contains the implementation context and preparation log; this final status update is local because the backend PR had already merged when frontend validation finished. Production migration, Sarvam publishing and live call verification remain pending.

### 2026-12-22 — Verify the morning Sarvam standup persistence

- Read Sarvam analytics for the 09:00 IST call window and inspected the active morning campaign configuration. Verified one connected 135.59-second Telugu call starting at 09:00:18 IST, with extracted agenda answers and summary. The campaign used Aarti version 4, had no webhook configured, and supplied empty briefing and business-date inputs. The owner-confirmed variable was no even though the completion outcome was yes. Read-only production Supabase checks confirmed the voice standup table was absent and no business-scoped clarification had a voice answer updated on that India date. The morning answers therefore remain in Sarvam pending review and import. Updated Sections 2 and 11 and this log in `context.md`; no application, campaign, API, schema, production data or deployment changes. Application tests were outside this hosted investigation.

### 2026-12-22 — Recover the first morning standup and prepare the live backend handoff

- **Production schema and recovery.** With the owner's instruction to complete the integration, previewed and applied only `20261217154237_voice_standup_calls.sql` through the existing migration runner. Confirmed migration history, the private table's enabled RLS and denied `anon`/`authenticated` select privileges. Inserted one idempotent historical morning call record from verified Sarvam analytics, preserving available reported agenda answers with an explicit identity-review notice. Read it back with the recorded time and duration and verified a saved summary. No authoritative ledger, workforce, client or project updates were made.
- **Agent.** The actual call transcript showed an availability-first greeting, so `owner_confirmed=no` was correct. Updated Aarti's draft greeting, identity and permission gates, exact-payment and daily-briefing rules, and financial output extraction while preserving the current language and tone configuration. Confirmed the saved prompt and generated intro translations, tested identity-before-permission and wrong-recipient handling in synthetic text conversations, and published committed version 4. No additional telephone call was placed. Version 4 is the intended backend call version.
- **Hosted checks and next work.** Verified the deployed public OpenAPI lists the voice history, callback and project-lookup endpoints, `/health` and `/ready` return 200, and the history and deliberately unauthenticated callback requests return 401. Both Sarvam campaigns still use independent schedules with no callbacks. Prepared the official portable Azure CLI in the ignored local development directory and initiated account authorization. Prepared the 14 non-API-key Azure settings, including independently generated callback and lookup secrets, in an ignored local file with verified current-user and SYSTEM-only Windows ACLs. Scheduling is disabled in the file. The owner chose to enter the Sarvam workspace API key and IDs directly in Azure settings; the CLI sign-in and confirmation of those settings are pending. A single dialing schedule and authenticated callbacks must be verified before enabling the backend. Updated Sections 2 and 11 and this log in `context.md`. No application source, receipt API, Git or deployment changes in this stage.

### 2026-12-22 — Transition the configured production standup schedule

- The owner reported adding the Azure voice environment settings. Independently verified hosted database readiness (200), authenticated callback processing against a deliberately nonexistent call ID (404 after authentication), and authorized read-only project lookup (200). Paused both existing Sarvam campaigns and confirmed their paused states to prevent duplicate outbound calls. Requested the owner set `VOICE_STANDUP_ENABLED=true` in Azure. Azure CLI authorization expired, so the API key, scheduler enablement and Always On setting could not yet be independently verified. The next scheduled call and saved callback outcome remain pending. Updated this log in `context.md`; no application, schema, ledger or Git changes and no extra dial.

### 2026-12-22 — Map confirmed Aarti standup answers into business records

- **Decision and backend.** The owner approved structured writes to the relevant existing tables after confirmed voice answers. Implemented purpose-specific actions, strict validation, tenant-scoped canonical and verified-alias matching, dated operational events and workforce participants, progress notes, named milestones, actual attendance, explicit assignments, new clients and projects, reminders, and exact payment context or explicitly unrecorded payments. Changed `app/modules/voice/agenda.py`, `worker.py`, `router.py`, and added `structured_models.py`, `structured_records.py`, `structured_payments.py`, `structured_updates.py` in the same module. Save call-time payment references and versions, reject stale or contradictory payment answers, preserve original receipt fields, and resolve matching pending questions in the same transaction. Preserve reported unmatched names with review reasons, maintain callback idempotence and isolate invalid actions. The existing receipt endpoint contract and single integer ledger are unchanged.
- **Schema and API.** Added `supabase/migrations/20261222134242_voice_structured_updates.sql` with private call reference/result columns, a voice-specific clarification resolution actor rule, and call-linked audit provenance. Added participant summaries to events in `app/modules/directories/schemas.py` and `repository.py`; voice history returns structured results in addition to the readable summary. Existing public table layout and ingestion routes are preserved. No production migration or historical standup business writes were performed.
- **Agent and frontend.** Updated `app/modules/voice/README.md` with the structured extraction contract and release order. Applied the matching extraction variable and conversation changes to Aarti draft version 5 via Sarvam MCP; verified saved prompt and exact extraction text. The committed agent version remains 4. Updated the designated frontend checkout's `src/app/shared/operations-screen.html`, `src/app/shared/operations-screen.ts` and `tests/operations.spec.ts` to show event workforce participant tags and date-only events where no time was supplied.
- **Validation and release.** Extended `tests/test_directories.py` with a disposable UTF-8 PostgreSQL callback regression covering the morning and evening agenda, alias/project/client resolution, multiple workers, owner meetings, incomplete records, conflicting and stale payments, late receipt arrival, exact amounts, category-derived client context, pending-question resolution, onboarding, duplicate prevention, future attendance rejection, audit linkage, malformed extraction, identity gating and callback replay. All 42 backend tests passed (existing HTTP 413 deprecation warning); Angular production build and all 27 Playwright tests passed. Python compilation and both Git diff checks passed. Updated Sections 2, 3, 5, 8, 11, 16, 17 and this log in `context.md`. Backend `feat/voice-structured-updates` and frontend `feat/voice-event-participants` contain local changes; no commit, push, production deployment, agent publication or extra telephone call performed. Remaining release work is migration, backend and frontend deployment, publication of Aarti version 5 and pinning that version in Azure, then verification of actual scheduled calls and extracted answers. The recovered historical call remains review-only because identity confirmation was missing.

### 2026-12-22 — Investigate the delayed evening standup

- At approximately 21:27 IST verified both former Sarvam campaigns were paused, Sarvam analytics returned no evening attempts, and production Supabase had no evening slot row. Azure CLI account access required a new login. Probed the deployed backend's health and readiness endpoints, both returning HTTP 200. The normal scheduler then claimed the 21:00 slot at 21:28:34 IST, within its existing 30-minute window, and submitted exactly one attempt on agent version 4. Read-only database verification subsequently found connected status, a callback completion timestamp of 21:29:18 IST, approximately 33 seconds of call duration, a persisted summary and zero captured question answers. Sarvam analytics had not yet exposed the attempt at the last check. Azure idle/unavailable application state is the leading explanation, with the actual cause requiring Azure Always On and activity/log verification. Documented the finding and required continuous scheduler availability in Sections 2 and 11 and this log in `context.md`. No application, schema, Git, configuration or campaign changes, and no manual outbound request; the approved scheduled call was submitted by FastAPI following the health probes. No application tests were rerun for this hosted investigation.

### 2026-12-22 — Disambiguate business entities during Aarti's calls

- **Decision and backend.** Require Aarti to consult current business records for uncertain names and newly mentioned projects, confirm the project and its client, ask for missing applicable context and revisit unanswered confirmation questions before the closing summary. Extend the existing authenticated project lookup in `app/modules/voice/project_lookup.py` with workforce, client and vendor searches, using tenant-scoped canonical and verified alias matching and returning up to five active candidates with readable qualified references. `app/modules/voice/structured_records.py` resolves qualified references against existing business records and rejects non-unique matches. `agenda.py` supplies specialization, and `router.py` includes unresolved questions in the persisted call summary. No new tables or migration, frontend change, receipt API change or production data update is required.
- **Agent and documentation.** Inspection of Sarvam draft version 5 confirmed that the lookup tool was absent. Created and enabled `lookup_project_site` on the draft, with the actual backend endpoint and result template, and saved the previously configured lookup key in the provider's secure workspace secret store. Sarvam MCP requires manual secure credential binding in its console; the draft tool is awaiting that binding. Updated prompt instructions to use record lookup results plus briefing, ask distinct candidate choices, confirm project and client together, and complete the outstanding-question pass. Updated structured extraction and added `unresolved_details`; the dry run and saved readback confirmed the prompt and variables, including null optional webhook configuration. Updated `app/modules/voice/README.md`, Section 11 and this log in `context.md`. No agent publication, live call, production deployment or Git publication performed.
- **Validation.** Extended `tests/test_directories.py` to cover identical workforce names with distinct specializations, a confirmed qualified participant reference, verified aliases, inactive and other-business exclusion, directory search, and unresolved call-summary persistence. The first disposable PostgreSQL start used its default port and failed to bind; restarted it on the intended loopback test port 55432. Both focused regressions and all 42 backend tests passed with the existing HTTP 413 deprecation warning. Actual authenticated Sarvam lookup and telephone conversation verification remain pending after credential binding and the coordinated release.

### 2026-12-22 — Publish structured voice and event participant changes for review

- The owner authorized backend and frontend pull requests. Verified that both branches are based on their current remote main, both repositories belong to AshruthKadira, and the current GitHub credential has push access. Published [frontend PR #6](https://github.com/AshruthKadira/MG-OS-FRONTEND/pull/6) at `b4e00af` from the designated Angular checkout, including the event participant display, date-only formatting and browser regression in the three files recorded above. Published [backend PR #6](https://github.com/AshruthKadira/MG_API-FAST_API-/pull/6) from `feat/voice-structured-updates` at implementation commit `403804b`, with the structured-update handlers, authenticated lookup expansion, call history and audit changes, migration, directory participant response, regression tests, voice runbook and this updated `context.md`. The prior validation comprises all 42 backend tests and all 27 frontend browser tests plus the Angular production build. Git diff checks passed; no source changes were made for this PR preparation. The untracked environment example, promotional output and unrelated scripts are excluded. Production migration, merging, agent credential binding/publication and live verification remain pending.

### 2026-12-22 — Install Impeccable for frontend design work

- The owner requested the Impeccable installer. Verified the npm package metadata and official project documentation, inspected installer options, and ran `npx --yes impeccable install --providers=codex --scope=project --yes` in the designated Angular Git checkout. The installer succeeded; verified version 4.13.20 in `.agents/skills/impeccable/SKILL.md` and creation of `.codex/hooks.json`. The installation is project-local and requires Codex hook approval for automatic checks. Updated this log in `context.md`. No application source, dependency manifest, database, API, Git publishing or deployment changes. Application tests were outside this tooling-only task. The installed files are local and uncommitted, separate from the existing frontend pull request.

### 2026-12-22 — Review and declutter the live Angular workspace

- **Design direction.** The owner requested an end-to-end UI analysis and clutter reduction using Designly Director. Reviewed existing live desktop and mobile screens with synthetic business data, delegated independent hierarchy/typography and workflow analysis, and retained the established brand, typography, routes and real application workflows. The baseline showed repeated dashboard counts and identity, competing boxed tabs, mobile tables hiding finance/record actions, directory tasks below long lists and unsupported decorative sign-in controls. The updated dashboard and workspace group related information, use quieter navigation and consistent controls. Existing design preview fixtures continue to provide the original Stitch preview for regression coverage; the production/live interface is the focus of the improvement.
- **Changes.** In the designated Angular checkout changed `src/app/shared/workspace-frame.html`, `workspace-frame.ts`, `operations-screen.html`, `operations-screen.ts`, `src/styles.css`, `src/app/features/home/live.html`, `home/live.ts`, `clients/live.html`, `clients/live.ts`, `clients/related.html`, `projects/live.html`, `projects/live.ts`, `projects/details.html`, `login/screen.html` and `login/reset-password.ts` (feature paths are under `src/app/features/`). Reworked fold-level financial/attention hierarchy, mobile row labels and amount visibility, secondary action affordances, editor focus, compact filter controls, form grouping and disabled/focus states. Preserved supported CRUD, session/auth/recovery, theme and interaction sounds. Corrected date-only chart/milestone formatting for India-local users and ensured the mobile chart shows all six buckets. No backend API, schema, production data, dependency or deployment changes.
- **Validation.** Added specific mobile record/navigation and India-local chart-date regressions to `tests/operations.spec.ts`. Production Angular build passed on Node 22.22.3; all 29 Playwright tests passed and the four affected tests passed again after the final form-focus and disabled-state refinement. The final production build passed again. Inspected before/after screenshots across live routes, selected subviews and forms at 1440×900 and 390×844, with dark-mode checks; no page-wide horizontal overflow in captured screens. The in-app browser connection was unavailable, so used the existing Playwright Edge test runtime and local built application with stubbed APIs. Independent visual QA identified mobile chart clipping and excess toolbar/card spacing, which were addressed and rechecked in final rendered screenshots. Updated Section 10 and this log in `context.md`. Local application changes remain uncommitted; no Git publishing, live rollout or production tests performed.

### 2026-12-23 — Run the updated UI against the local integration stack

- Started Docker Desktop and ran the existing `dev/local/stack.ps1 start` and `serve` against the explicitly designated Angular checkout, using Node 22.22.3. The local stack applied pending migrations `20261217154237_voice_standup_calls.sql` and `20261222134242_voice_structured_updates.sql` to loopback PostgreSQL port 55322, prepared local Auth and Azurite, and rebuilt the improved Angular application. Voice dialing was explicitly disabled for this local server. Verified `/ready` returned ready (200), `/config.json` had live mode and the local Supabase gateway, `/home` served Angular (200), and existing local owner sign-in, membership and dashboard returned 200. Left the running same-origin Angular/FastAPI server at `http://127.0.0.1:8010`. Updated this log and date in `context.md`; no application source, production database, production settings or Git publishing changes. The validation was read-only beyond the local stack setup and local migrations.

### 2026-12-23 — Open the frontend decluttering pull request

- The owner requested a frontend PR. Verified previous frontend PR #6 was merged and created `feat/ui-workspace-declutter` from current frontend main `3ed6981`. Committed only the 16 application and regression-test files documented above at `206fc38`, pushed to AshruthKadira's repository and opened [frontend PR #7](https://github.com/AshruthKadira/MG-OS-FRONTEND/pull/7). Staged diff check passed. The prior 29 Playwright tests, four focused reruns, production build, rendered QA and local integration checks are recorded in the PR description; no new source edits or test execution were necessary for publication. Impeccable skill/hook files are local and excluded. Updated this separate backend repository's `context.md` with the cross-repository PR link and retained the log locally because the requested PR is frontend-only. No production migration, deploy or merge performed.

- **Scope verification requested by the owner.** Read the actual GitHub PR #7 file list at `206fc38` and compared the frontend branch with remote main. All 16 files are Angular view templates, UI component presentation/focus/navigation logic, shared styles and the two UI regressions. No changes to core API clients, auth/session services, routes, backend, database, dependencies, CI/CD, environment, or installed skill/hook files. Diff check passed and GitHub test was in progress at verification. Updated this log in `context.md` only; no PR source edit or additional test run was needed.

### 2026-12-23 — Diagnose missed morning Sarvam standup

- Read-only production checks found no standup row for December 23, while the two December 22 outcomes remained. Hosted `/health` and `/ready` returned 200 and the project lookup OpenAPI contract showed the new deployed build. Verified the structured migration was absent from migration history and both new private columns were missing. Supabase Postgres logs recorded 54 undefined `transaction_refs` column errors between 09:00 and 09:30 IST, proving the scheduler was running but the preparation transaction could not commit. The existing runner's production dry run succeeded and listed only `20261222134242_voice_structured_updates.sql`. Sarvam MCP and Azure CLI require reauthentication; no call or deployment modification was performed. Requested authorization to apply the missing tested production migration before the 21:00 slot. Updated Section 11 and this log in `context.md`. No application code change or test rerun for this investigation.

### 2026-12-23 — Apply the missing production voice migration

- After explicit owner approval, the existing `supabase/migrate.ps1 -Apply` runner previewed and applied exactly `20261222134242_voice_structured_updates.sql` to the confirmed production project. Verified its migration history, both non-null JSONB columns, validated clarification-resolution actor constraint, audit function's voice-call attribution, denied browser-role SELECT on the private call table and preservation of both historical December 22 call rows. Hosted `/health` and `/ready` returned 200. The scheduler schema failure is resolved. Updated Sections 2, 5, 8, 11 and this log in `context.md`. No source edits, extra call, Git publication, production application/settings change or test rerun. Next scheduled dispatch/callback and version 5 credential binding/publication remain pending.

### 2026-12-23 — Open the Sellbird dashboard

- Verified the existing standalone dashboard at `http://127.0.0.1:5555` returned 200 and used its private unlock link to open the default browser after the in-app connection was unavailable. No worker, outreach, data or configuration change. Updated this log in `context.md`; no application tests or code changes were needed.

### 2026-12-23 — Prepare Sellbird pilot outreach

- Inspected the standalone pipeline, existing approved target segments and portfolio-based writing rules. Confirmed 20 company inboxes plus one separate form record, zero eligible prospects, campaigns and outbox drafts. Ran existing free published-address verification for all 20; 19 inconclusive, one invalid result, with no dedicated verifier credentials configured. The invalid result needs a refreshed contact route before outreach. Prepared `D:/sellbird/data/mahendra-pilot-outreach-drafts-2026-12-23.md` with 20 individual review drafts, a single introduction per recipient and service-specific partnership angles. No status was upgraded, draft was queued, email was sent, or paid service was used. Existing manual review and five-send ceiling remain applicable. Updated Section 16 and this log. No application source, API, schema, production data or deployment changes.


### 2026-12-23 — Add manual voice standup triggers

- Investigated the evening delay: the production slot and Sarvam attempt were initially absent. The hosted health/readiness probes returned 200 and the existing scheduler submitted at 21:14:50 IST; connected callback persisted at 21:15:47 IST with no summary. Azure account login is unavailable, so Always On remains unverified. No extra manual call was placed.
- Implemented `POST /api/v1/businesses/{business_id}/voice-calls/trigger` accepting morning/evening, using active membership and the configured voice business, enabled settings and India calendar date. Shared preparation and dispatch in `app/modules/voice/worker.py` and `router.py`; the existing daily unique claim is committed before calling Sarvam, so concurrent manual/scheduled requests cannot dial twice. A previously claimed slot returns 409 and failed/uncertain submissions remain recorded for review. No new schema, receipt contract or environment variable.
- Updated `app/modules/voice/README.md` and the designated Angular checkout's `src/app/core/backend.ts`, `src/app/shared/operations-screen.ts` and `.html` with confirmed morning/evening action buttons, refresh and submission feedback. Added a regression to backend `tests/test_directories.py` and frontend `tests/operations.spec.ts`. Five voice-related backend integration tests and both focused browser tests passed. The first full backend run lacked the Azure SDK on the default Python path; rerunning with the existing local Azure test dependencies gave 43 passed and one existing HTTP 413 deprecation warning. Updated Section 11 and this log in `context.md`. Changes are local, awaiting authorized release. No production settings or application deployment changes.

### 2026-12-23 — Publish manual standup review branches

- Owner requested separate pull requests. Verified both remote main trees match the tested local baseline and AshruthKadira has push permission. Published frontend [PR #8](https://github.com/AshruthKadira/MG-OS-FRONTEND/pull/8) at `56ce7a8` and prepared backend branch `feat/manual-voice-standup-trigger` from `origin/main` with the four backend source, runbook and regression files plus `context.md`. Review requires backend availability before frontend release. Prior validation: 43 backend tests passed, both focused frontend tests passed, staged diff checks passed. No extra call, migration, merge or direct production deployment authorized.

### 2026-12-24 — Verify manual standup pull requests

- Confirmed [backend PR #7](https://github.com/AshruthKadira/MG_API-FAST_API-/pull/7) and [frontend PR #8](https://github.com/AshruthKadira/MG-OS-FRONTEND/pull/8) are open against main, with five and four changed files respectively. Updated this log with review links. No new source changes, test reruns or production operations.

### 2026-12-27 — Check production schema readiness for business metrics

- **Status and scope.** Completed a read-only structure assessment against the owner's financial, leading, lagging, strategic and North Star formulas. Updated `context.md` Sections 5.7, 16 and 19. The existing last-updated date already matches this review.
- **Findings.** The current schema can hold core cash and project operations inputs. The primary gaps are dated accounting and invoice facts, cost attribution and baselines, and structured capture of opportunity, workforce capacity, feedback and decision history. The existing ledger remains the source for cash movements. Reporting rules and source selection are proposals awaiting business confirmation and source-data review.
- **Validation.** Queried production PostgreSQL catalogs for the application table inventory, column types, relevant foreign keys and the milestone completion trigger. Cross-checked them against the checked-in migrations, current dashboard and ledger source, project and workforce schemas and existing directory tests. Production business rows were outside the requested check. Application tests were outside this documentation change.
- **Database/API and release impact.** Production metadata reads and repository documentation only. No migrations, application changes, data writes or deployment.
- **Remaining work.** Gather the confirmed source data and match it to the required business records before approving new tables, imports, views or metric definitions. Confirm time baselines, GST treatment, expense and receipt allocations, operating cash classifications and reporting periods.

### 2026-12-27 — Implement the Business Metrics workspace

- **Status and decision.** Implemented locally. Give the three North Stars the first section, with a separate recorded net cash movement measure and a browsable catalog of the 35 financial, leading, lagging and strategic definitions. Use current-month, quarter and calendar-year-to-date cutoffs in Asia/Kolkata. Display actual on-time rates where recorded dates support them. Display missing-source, missing-date and empty-period states explicitly.
- **Files.** Added `app/modules/dashboard/metrics.py` for the definition catalog and read-only calculations, extended `app/modules/dashboard/router.py` with the authorized metrics endpoint, and extended `tests/test_directories.py` with database and API coverage. In the designated Angular checkout, added `src/app/features/metrics/live.ts` and `live.html`, linked the page via `src/app/routes.ts`, `src/app/shared/workspace-frame.ts` and `src/app/features/home/live.html`, and added a regression to `tests/operations.spec.ts`. Updated Sections 2, 10, 11, 16 and 19 of `context.md`. Local visual checks are under the ignored `.local-dev/ui-review/business-metrics/` directory.
- **Database and API impact.** Additive authenticated `GET /api/v1/businesses/{business_id}/dashboard/metrics`. The query uses the existing membership scope, ledger, milestones and projects. There is no migration, production database access, ingestion change or third-party data connection in this task.
- **Validation.** All 44 backend tests passed on disposable local PostgreSQL with the existing HTTP 413 deprecation warning. All 31 Angular Playwright tests passed, the focused metrics regression passed again after the final mobile refinement, and the final production build passed. Signed in through local Supabase in Edge, followed the Home link, verified the real FastAPI response, opened definitions and inspected the desktop and mobile renders in light and dark mode. Used the project Edge runtime after the in-app Browser connection was unavailable. Both repository diff checks passed. The isolated preview is running at `http://127.0.0.1:8010/metrics` with voice dialing disabled.
- **Remaining work.** Release the paired backend and frontend changes when authorized. Connect the approved accounting, receivable and operational source data and agree the operating cash mapping and historical project baselines before enabling the remaining calculations. The three North Star values remain unavailable until those dependencies are met. No commit, push or deployment was performed.

### 2026-12-27 — Prepare Business Metrics pull requests

- The owner authorized separate backend and frontend pull requests. Prepared `feat/business-metrics` from each repository's current `main`, carrying over the tested metrics implementation and, in the backend, the relevant `context.md` sections. The existing source trees on both branches matched the respective `main` baselines before applying the metrics changes. Unrelated local files and documentation edits are outside these PRs.
- The earlier 44 backend tests, 31 frontend browser tests, focused metrics rerun, production build and local integration check cover the implementation. The pull request checks will validate the review branches. There is no additional application change, schema migration or production data change from preparing the PRs. Release the backend before the frontend.

### 2026-12-27 — Open the Business Metrics pull requests

- Opened [backend PR #8](https://github.com/AshruthKadira/MG_API-FAST_API-/pull/8) and [frontend PR #9](https://github.com/AshruthKadira/MG-OS-FRONTEND/pull/9) against the corresponding `main` branches at the owner's request. Used isolated worktrees and cross-linked the PRs. Sections 2, 10 and 19 of `context.md` record the review status. Release the API before the UI.
- GitHub confirmed both PRs were open with the four expected backend files and six expected frontend files. Staged diff checks passed. Prior application validation is recorded above and was carried over on identical source baselines. This publication updates documentation and review branches. No application logic, migrations, production data, merge or deployment changes were made during publication.
