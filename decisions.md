# Mahendra OS implementation decisions

## 2026-12-12

- Use loopback PostgreSQL with a disposable database and synthetic receipt data for local regression tests. Mock Azure calls. Hosted staging remains pending.
- Preserve the Azure ASGI target. Add `GET /health` for liveness and `GET /ready` for database connectivity. Cross-origin browser requests require explicitly configured origins.
- Include a credential-free development settings reference as requested in the current brief. It selects the development ledger by default.
- Start the business schema with identity and membership. Connect Supabase token verification and profile selection before exposing business APIs. Implement directories before ledger enrichment, followed by classification, documents and dashboard integration.
- Use explicit read grants and RLS for profiles, active memberships and their businesses. Keep these tables read-only to browser roles. Trusted provisioning will create profiles and memberships.
- Validate user JWTs against the configured Supabase issuer's public signing keys. This requires an ES256 or RS256 signing key. Keep the receipt API-key path independent. Resolve roles from active PostgreSQL memberships when serving `GET /api/v1/me`.
- Run backend checks against an ephemeral PostgreSQL service in GitHub Actions. Frontend browser and build checks run in the sibling Angular directory.

### Owner decisions

- Owners and admins are the two business membership roles. Both have the same CRUD permissions within their business.
- Client status is either `active` or `inactive`.
- One agreement is allowed per contractor per project. Enforce the pair's uniqueness in the engagement migration.
- Payment categories and split-payment rules are deferred.

### Business directories implementation

- Resolve and lock active membership for every tenant-scoped operation in the same database transaction. Apply identical CRUD rules to owners and admins.
- Use composite foreign keys to enforce same-business client, project and contractor associations. A generated contractor type lets the database reject employee IDs for agreements. Deletion of records referenced by another entity returns a conflict.
- Begin audit history with automatic directory triggers. Keep the actor and changed field names, and omit contact details and free-form notes from snapshots.
- Keep alias verification explicit. New aliases default to unverified and case-insensitive duplicates for the same client are rejected. Different clients may share an alias, so a later classifier must detect ambiguity.
- Apply the same alias verification and duplicate rules to vendors. Use Supabase recovery email for password resets and enable the new-password form after a provider recovery event.

### Remaining dependency order

1. Finish business membership administration and authentication lifecycle. Rehearse the hosted configuration in isolated staging when the resources are available.
2. Complete project, workforce and agreement screens and dependencies. Add vendor, event, reminder and attendance workflows.
3. Add the ledger links and manual context workflow, then authorized Azure document handling. Payment categories and split payments stay deferred.
4. Add durable Laya processing, review and model status. Verify the actual private Laya contract and evaluate real confidence against confirmed examples.
5. Connect operational dashboard totals to verified source data. Complete backup and restore rehearsal, hosted end-to-end checks and release review before requesting production approval.

## 2026-12-13

- Set milestone completion timestamps in PostgreSQL. Preserve the first timestamp while a milestone remains completed and clear it when the milestone is reopened.
- Keep project aliases explicitly verified and unique per project after case normalization. Allow the same alias on different projects so conflicting real-world names can be reviewed.
- Route live project operations through a reactive Angular screen that uses the established design tokens and versioned API. Keep the Stitch preview available through preview configuration.
- The owner confirmed the existing integer-keyed ledger and approved configurable payment categories. Split payments remain deferred. Preserve OCR evidence and determine completeness from direction and category flags.
- Maintain one typed workforce profile per person, synchronize active/inactive status, and prevent overlapping attendance sessions. Use India site time for attendance dates.
- The owner approved a central agent question repository. Queue missing ledger context after commit. Other agents can open questions against supported domain fields. Resolve through validated, tenant-scoped writes with audit and stale-answer checks. Voice and Laya connections remain future integrations.
