# Mandatory repository instructions — Mahendra OS

These instructions apply to work throughout this repository, subject to any applicable higher-priority instructions and authorized scope.

## Required before every task

- Read the entire latest root-level `context.md`, including Section 0 (mandatory workflow) and Section 19 (decision and change log), before implementing or modifying anything. Repeat this for new tasks, follow-ups and resumed sessions.
- Inspect the relevant existing source code and tests; `context.md` describes intended architecture and historical observations, not proof of deployed state.
- If `context.md` is unavailable, stop implementation and report the blocker. If instructions conflict with the documented decisions, resolve them according to Section 0.

## Required before finishing every task

- Update affected sections of `context.md` to reflect the current decisions, implementation status, risks and plans.
- Append a dated entry to Section 19 for every material decision and task that changes repository files, listing changed files, rationale, database/API impact, validation results and remaining work. Log investigations and deferred or rejected decisions too; distinguish plans from implemented and verified changes.
- Update the last-updated date and include the documentation with the corresponding code change in the same commit or pull request when using Git. Do not create a commit, push or deploy without appropriate authorization.
- Do not include secrets or sensitive business data in the log. Do not claim tests or deployments that did not happen.
- A task involving decisions or changes is incomplete until the context has been updated. Report any inability to update it explicitly.

## Safety and scope

Follow all non-negotiable architecture and production safety rules in `context.md`. Preserve the existing transaction ingestion workflow and `transactions_live` ledger. Do not make unauthorized production changes. Start with the current P0 milestone unless the owner directs otherwise.
