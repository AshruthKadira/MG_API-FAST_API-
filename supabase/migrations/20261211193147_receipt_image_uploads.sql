-- Override mg.receipt_ledger in the migration session for an isolated dev ledger.
CREATE SCHEMA IF NOT EXISTS receipt_uploads;
REVOKE ALL ON SCHEMA receipt_uploads FROM PUBLIC;

DO $$
DECLARE
    ledger regclass := COALESCE(NULLIF(current_setting('mg.receipt_ledger', true), ''),
                                'public.transactions_live')::regclass;
    queue_name text;
BEGIN
    SELECT n.nspname || '.' || c.relname INTO STRICT queue_name
    FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE c.oid = ledger;
    IF octet_length(queue_name) > 63 THEN
        RAISE EXCEPTION 'Qualified receipt table name exceeds 63 bytes';
    END IF;

    EXECUTE format('CREATE TABLE receipt_uploads.%I (
        transaction_id integer PRIMARY KEY REFERENCES %s(id) ON DELETE CASCADE,
        sha256 text NOT NULL UNIQUE,
        received_at timestamptz NOT NULL,
        content_type text NOT NULL,
        image bytea,
        attempts integer NOT NULL DEFAULT 0,
        retry_at timestamptz NOT NULL DEFAULT now(),
        uploaded_at timestamptz,
        CHECK ((image IS NULL) = (uploaded_at IS NOT NULL))
    )', queue_name, ledger);
    EXECUTE format('REVOKE ALL ON TABLE receipt_uploads.%I FROM PUBLIC', queue_name);
    EXECUTE format('CREATE INDEX ON receipt_uploads.%I (retry_at, transaction_id)
                    WHERE uploaded_at IS NULL', queue_name);
END $$;
