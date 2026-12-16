# Mahendra OS data architecture

## Current migration schema

![Current migration ERD](current.svg)

[Open the full-size diagram](current.svg) · [Edit the Mermaid source](current.mmd)

The current ERD shows the tables and foreign keys reproduced from the repository migrations in disposable PostgreSQL. The reproduction starts with the documented receipt ledger and a minimal Supabase Auth table. It describes the schema this checkout builds. The hosted Supabase catalog was outside this inspection.

- `business_members` joins businesses to Supabase-backed user profiles. The membership roles are owner and admin.
- Child records use composite foreign keys to keep client, project, workforce, and vendor references within the same business. Agreement uniqueness covers the business, project, and workforce member, and an agreement can reference only a contractor.
- `audit_logs` retains business and record identifiers for history. Its references are stored values, so PostgreSQL has no foreign-key constraints from the log to the original records.
- `receipt_uploads."public.transactions_live"` is the private receipt image queue for the default ledger. Its transaction ID is both the primary key and a foreign key. A ledger row can have zero or one queued image record.

## Target schema

![Target application ERD](target.svg)

[Open the full-size diagram](target.svg) · [Edit the Mermaid source](target.mmd)

The target ERD covers 27 application tables plus Supabase Auth. The current ERD was extracted from PostgreSQL after applying all local migrations. Its 31 tables and 63 foreign keys also include three private queues for receipt images, file delivery and ledger questions. The audit relationship in the target diagram represents logical business scoping.

Configurable categories define direction and which links are required. The existing integer ledger holds optional links and classification metadata. The shared agent question repository accepts both integer and UUID target identifiers and applies validated answers through FastAPI. Split-payment allocation remains deferred.

In both diagrams, the circle means optional, the single bar means one, and the crow’s foot means many. The current diagram shows selected columns to make keys and constraints easier to read.
