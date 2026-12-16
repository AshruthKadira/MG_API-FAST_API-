# Deploy the Supabase schema

Use the Supabase CLI v3 and sign in with `supabase login --output-format text --agent no`. If the CLI is only installed through the local stack and `supabase` is absent from `PATH`, sign in from the backend repository root with the bundled Windows CLI.

```powershell
& '.\.local-dev\supabase-cli\node_modules\@supabase\cli-windows-x64\bin\supabase.exe' login --output-format text --agent no
```

The migration script targets the Mahendra OS production project by default. Use `-ProjectRef` to rehearse against a staging project that already has a copy of the legacy ledger schema.

From the backend repository root, preview the pending migrations in PowerShell.

```powershell
.\supabase\migrate.ps1
```

After reviewing the preview and verifying staging and the production backup, apply the migrations.

```powershell
.\supabase\migrate.ps1 -Apply
```

The script runs the checked-in `supabase/migrations` in timestamp order and lets Supabase record each applied version. A subsequent run previews or applies the remaining versions. The existing `public.transactions_live` table is a prerequisite. `dev/local/legacy-ledger.sql` is a disposable development baseline.

The ledger migration adds context columns and foreign keys, enables row-level security, and revokes direct ledger access from browser roles. Verify writes with the production FastAPI database role in staging, including a receipt using the existing Shortcut payload. Existing receipts retain their IDs and stored values. Historical business ownership backfill is a separate operation.

After migration, provision the business and its admin or owner using the matching Supabase Auth user UUID in `user_profiles` and an active row in `business_members`. Verify live sign-in through `/api/v1/me` and test the receipt route.
