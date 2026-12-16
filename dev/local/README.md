# Mahendra OS local integration environment

Run this stack to exercise the Angular app, FastAPI, Supabase Auth, PostgreSQL and Azure Blob delivery on one machine. It reconstructs the documented receipt ledger and applies the repository migrations in order to an empty local database. The seed creates one demo business and owner with a generated password.

## Prerequisites

- Windows PowerShell, Docker Desktop running Linux containers, and Python 3.12.
- The Angular checkout next to this repository, or pass `-Frontend D:\path\to\frontend`. Use a Node release supported by the frontend's `package.json`. The script uses the frontend's existing bundled Node when present.
- Microsoft Edge for the browser smoke test. The first start downloads pinned Supabase CLI 3.6.0 and local Docker images.

## Start and open the app

From the backend repository root, start the local dependencies and prepare the environment.

```powershell
.\dev\local\stack.ps1 start
.\dev\local\stack.ps1 serve
```

Serve builds Angular and serves it at **http://127.0.0.1:8010** alongside FastAPI. It runs in the foreground. Local Swagger, readiness and the password reset inbox are available at **http://127.0.0.1:8010/docs**, **http://127.0.0.1:8010/ready** and **http://127.0.0.1:55324**. Sign in as `owner@mahendra.test` using the password in `.local-dev/stack/owner-password.txt`.

The launcher builds the Angular checkout at `D:\frontend` by default. Use port 8010 for the live Home Dashboard and operational screens backed by the local database. A plain `npm start` in the frontend opens the preview by default. The frontend can load public settings from its environment or `.env.local`. The local stack serves its own isolated browser settings on port 8010.

If the local app is already running, `serve` prints its URL and process ID. To rebuild after editing the frontend, stop the current `serve` session with Ctrl+C and run `serve` again. If another process has either application port, the launcher reports the port and process ID before starting a build.

| Component | Local endpoint | Role |
| --- | --- | --- |
| Angular and FastAPI | `127.0.0.1:8010` | Same-origin UI and business API |
| Supabase gateway | `127.0.0.1:55321` | Password sign-in, ES256 JWT and JWKS |
| PostgreSQL | `127.0.0.1:55322` | Database and migration history |
| Mailpit | `127.0.0.1:55324` | Captures local reset emails |
| Azurite | `127.0.0.1:10000` | Private `transactions` container |
| OCR fixture | `127.0.0.1:8011` | Azure Read API response for a synthetic receipt |

Use this stack on a trusted development network. Docker Desktop may publish the Supabase ports on all host interfaces even when the CLI uses a bridge configured for loopback.

`start` copies the local bootstrap and shared migrations into an isolated Supabase CLI workspace under `.local-dev/stack`. On later runs it applies pending migrations using that stack's migration history. Do not edit an already applied migration to make local changes. Restart `serve` after building frontend changes or changing configuration.

The generated `.local-dev/stack/backend.env` contains the local `DATABASE_URL`, local issuer, receipt business ID, and receipt API key. The browser configuration gets only the local public Auth key and uses the same origin for FastAPI. The same `public.transactions_live` table name works locally and in Azure because each environment uses its own database. Azure App Service supplies its production `DATABASE_URL` and Auth/storage settings and uses the regular `azure_app:app` entry point with TLS required.

## Verify and inspect

With `serve` running, open another PowerShell in the backend repo.

```powershell
.\dev\local\stack.ps1 smoke
```

The smoke checks perform Supabase password sign-in, verify FastAPI membership, submit a synthetic receipt, wait for archive delivery into Azurite, and compare downloaded bytes. Edge also opens a protected Angular route, signs in, checks the live dashboard, creates a synthetic client through FastAPI, and checks the persisted client and the updated dashboard count. Runs add demo data so you can inspect it afterward.

To inspect the schema locally in pgAdmin or psql, use the connection URI from `.local-dev/stack/backend.env`. For example, run these read-only queries in that database.

```sql
SELECT version FROM supabase_migrations.schema_migrations ORDER BY version;
SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE';
SELECT id, source, context_status FROM public.transactions_live ORDER BY id DESC LIMIT 10;
```

## Stop and resume

Stop the foreground server with Ctrl+C, then run `.\dev\local\stack.ps1 stop`. This preserves the PostgreSQL and Azurite data. To continue, run `start` and `serve` again. If you reset the demo password in the app, use the new password for sign-in and update the ignored password file for the smoke check.

This environment reproduces the app's documented schema and migrations with synthetic data. Its OCR fixture verifies the HTTP contract, parsing, and application persistence. Real Azure Vision recognition quality, Azure managed identity, hosted grants, and production schema drift need separate staging checks. Use test data only. See the [Supabase local CLI guide](https://supabase.com/docs/guides/local-development/cli/getting-started) and [Azurite connection guide](https://learn.microsoft.com/en-us/azure/storage/common/storage-connect-azurite).
