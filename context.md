# Mahendra OS — Engineering and Database Context

**Business:** Mahendra Interiors

**Purpose:** Repository context for developers and coding assistants working on the existing FastAPI backend.

**Status:** Target architecture and implementation plan; not a record of completed migrations.

**Last updated:** 2026-12-11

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
| Frontend | Angular application to be built and connected to the existing FastAPI backend |
| Authentication | Supabase Auth planned for application users; backend authorization and business membership checks required |
| File storage | Undecided; Azure Blob Storage preferred provisionally, with Supabase Storage and Google Drive as alternatives |
| Deep analytics | Power BI planned for a later phase |
| Voice agent | Future scope only; not currently integrated |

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
12. Deep analytics and the conversational daily standup are deferred. Do not introduce `ai_clarifications`, `ai_classification_logs`, `standup_sessions` or `standup_session_items` as part of the current 26-table plan.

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
    API <--> FILES[(Private file storage - provider TBD)]
    DB --> AUDIT[(Audit logs)]
    DB -. Future read-only reporting .-> BI[Power BI]
    DB -. Future .-> VOICE[Daily voice standup]
    VOICE -. Confirmed context via API .-> API
```

Laya inference must be asynchronous relative to receipt ingestion. An unavailable or slow local server must not prevent new transactions from being saved. Use a durable database-backed pending/retry mechanism initially; decide whether a separate queue is needed only after testing actual requirements.

## 5. Target database schema — 26 application tables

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
| role | text: owner, admin, manager, staff |
| is_active | boolean |
| created_at | timestamptz |

Unique `(business_id, user_id)`. Membership determines authorization, not an editable frontend role or user metadata claim.

### 5.3 Clients (3)

#### `clients`

- `id` uuid PK; `business_id` uuid FK.
- `name`, `phone`, `alternate_phone`, `email`, `address`, `city`, `client_type`, `source`, `notes` text.
- `status` text (at minimum active/inactive; lead/past lifecycle distinction is to be finalized, potentially derived from project history rather than duplicating status).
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

#### `project_aliases`

- `id` uuid PK; `project_id` uuid FK.
- `alias` text; `alias_type` text (e.g. nickname, location, historical_code); `is_verified` boolean; `created_at` timestamptz.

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

Contractor details do not need a company name or company-specific information. The parent `workforce` record represents the person. Enforce that each workforce member has exactly one appropriate subtype, never both; UNIQUE FKs alone do not enforce this. Use transaction-safe database constraints/triggers or controlled write functions. Parent and subtype statuses must be consistent; an inactive parent must not be treated as active.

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

Only contractor workforce records may have engagements. Current design assumes one consolidated engagement per contractor/project pair; enforce UNIQUE `(project_id, workforce_id)` if the owner confirms this rule. If independent agreements per pair or multiple allocations are needed, revisit this design before migration. No `contractor_engagement_id` in the transaction ledger under this assumption. Actual contractor payments are calculated from matching project/workforce IDs and the appropriate payment categories, not stored twice. Outstanding amount = agreed amount minus eligible recorded payments, with historical/opening balances reconciled where necessary.

#### `workforce_attendance`

- `id` uuid PK; `business_id` uuid FK; `workforce_id` uuid FK; `project_id` uuid FK nullable.
- `attendance_date` date; `check_in`, `check_out` timestamptz nullable.
- `status` text (present, absent, half_day, leave, holiday).
- `break_minutes` integer; `notes` text; `recorded_by` uuid FK to user_profiles nullable.
- `created_at`, `updated_at` timestamptz.

Allow multiple non-overlapping attendance sessions for the same person on one day. Validate timestamps, breaks and status combinations; calculate worked hours rather than store redundant totals. Contractor absence should not be inferred merely from a missing attendance record.

### 5.6 Vendors (2)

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

The category identifies payment purpose and which business entities must be known. Define categories with the owner before relying on the rules. Ensure category direction matches the transaction direction. Unique category names per business/direction are recommended.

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

**Proposed additional columns:**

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
- `file_name`, `file_type` text; `uploaded_at` timestamptz.
- File reference: original design used `file_url`; recommended final design stores `storage_provider`, `object_key` and optional `content_type`, `size_bytes` instead of persisting expiring signed URLs. Finalize storage metadata when selecting provider.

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
- File reference: original `file_url` proposal is subject to the same provider/object-key refinement as transaction_attachments.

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

## 6. Relationship diagram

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

Compute missing required fields dynamically rather than storing another `missing_fields` column. Unknown category/direction must be reviewed, not treated as complete. Recompute status whenever relevant context or category rules change. Current manual review uses transactions_live directly; no AI clarification table is required.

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

Desktop-first, mobile-friendly operations application. Use simple UI for the owner, searchable selectors and verified aliases. Maintain an operational home dashboard rather than replicating Power BI.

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

Inspect the actual repository before moving files. The following module layout is a suggested direction, not the current filesystem layout:

```text
backend/
  app/
    main.py
    core/                 # config, DB connections, authorization, logging
    modules/              # clients, projects, workforce, vendors, transactions,
                          # attendance, events, documents, reminders, audit
    services/             # context_builder, parser, classification, laya, storage, ocr
    integrations/         # apple_shortcuts, supabase, azure
  migrations/            # version-controlled database changes
  tests/                 # unit, integration, regression
```

Keep existing OCR/ingestion endpoints compatible. Add new versioned APIs for business CRUD, aliases, assignments, engagements, transaction filtering/context review, categories, events, attendance, documents and audit. Suggested future endpoints (not existing guarantees):

- `GET /health` and a readiness check with appropriate information exposure.
- `GET /transactions` and `GET /transactions/incomplete`.
- `PATCH /transactions/{id}/context` for validated context updates.
- `POST /transactions/{id}/classify` to enqueue/retry classification.
- `POST /classification/test` for dry-run model testing.
- `GET /context/business` and transaction-specific context endpoints restricted to appropriate backend/admin users.

Use FastAPI OpenAPI as the contract for Angular; consider generating typed TypeScript clients. Enforce authorization on the backend for every resource. Do not treat Angular guards as a security boundary.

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

The local launcher binds to the PC's configured Wi-Fi address on port 8000. To use an isolated local cluster with the current upstream backend, configure the cluster for TLS and set `DATABASE_URL` to its development connection URI.

For a PowerShell foreground session with the development settings in `.env`, run `python -m uvicorn azure_app:app --host 127.0.0.1 --port 8000` from the repository root. Substitute the current Wi-Fi address for `127.0.0.1` when testing from an iPhone. Direct execution of `.local-dev/run.py` requires the repository root on Python's import path and redirects output to `.local-dev/api.log`.

FastAPI requires a PostgreSQL connection string through `DATABASE_URL`. The upstream connection enforces TLS and uses a ten-second connection timeout. Set `TRANSACTIONS_TABLE=public.transactions_dev` in the local `.env`. Read-only inspection found that the existing Supabase dev table shares a project with the production ledger. Use an isolated dev database by default. A shared-project connection requires an explicit decision and a login restricted to the dev table.

Percent-encode reserved characters in the password portion of `DATABASE_URL`, including `@` as `%40`. Keep the `@` before the hostname as the delimiter and require TLS for hosted development connections.

Set `TRANSACTIONS_TABLE=public.transactions_live` in the production Azure App Service environment. The setting selects the insert table within the already configured database. The production database connection must reach the database containing that table, and its role must be able to insert into it.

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
- Review database functions, views, triggers, grants and migrations for least privilege. Restrict audit access and avoid exposing privileged functions to public API roles.
- Use backups with tested restore, TLS, explicit CORS origins, input validation and log redaction.
- Maintain regression tests and controlled CI/CD; deploy only after passing test environment checks.

## 13. File storage decision

Provider is not finalized. Azure Blob Storage is a provisional preference because the backend is already on Azure; compare Supabase Storage and Google Drive against storage volume, cost, access control, lifecycle, backup and usability requirements before deciding.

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
6. Transaction categories, additive migration of transactions_live, transaction attachments.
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

### Daily voice agent

The eventual evening standup should retrieve that day's incomplete transactions plus relevant unresolved items. Ask only for missing or uncertain business context. The owner will commonly use client aliases, project locations and workforce/vendor nicknames. Resolve these against the actual database and read back canonical client, project, workforce/vendor and payment purpose. Obtain explicit confirmation before persisting context through the same validated FastAPI APIs and audit triggers. Allow unknown or skipped responses and carry unresolved items forward. Later it may also capture attendance and significant business events.

A conversational model/provider, speech stack, session management and privacy/retention policy are not selected or implemented. No voice-specific database tables are part of the current 26-table schema. Add them later only if session tracking or clarification history is actually required.

### Power BI

Connect Power BI to PostgreSQL through a dedicated read-only reporting role and controlled reporting views. Planned deep analysis: cash flow trends, project profitability, expense categories, contractor dues, workforce utilization, vendor concentration, client/geographical growth and classification performance. Separate cash flow from actual accounting profit; reliable profitability requires complete cost/revenue allocation, historical reconciliation and handling of shared costs.

### Other possible enhancements

Quotations/invoices, payment schedules, procurement/material tracking, multi-entity transaction allocations, formal classification evaluation/history, inventory and advanced automation. These are deferred; do not create speculative tables or features unless requested and justified by confirmed business requirements.

## 17. Open decisions and known risks

- Existing Azure deployment and repository code have not yet been validated against the current workflow.
- Test environment hosting, cost, CI/CD and database migration tooling must be finalized after inspecting the actual repository and infrastructure.
- Current production RLS/grants and historical database quality must be rechecked. Fix permissions safely without breaking Apple Shortcuts.
- Decide client status/stage semantics, actual transaction category taxonomy and required context rules with the owner.
- Verify existing receipt timestamp timezone, amount semantics, direction, payment identifiers, and original OCR confidence usage.
- Confirm whether one contractor/project engagement is sufficient and whether single transactions commonly cover multiple projects or recipients.
- Define the authoritative status/provenance strategy for partially human-verified fields and reliable async job retry behavior before automatic writes.
- Select storage provider and finalize file metadata columns; decide handling of existing files, if any.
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
