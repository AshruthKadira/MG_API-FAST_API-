-- Snapshot the call-local payment positions and retain the disposition of each confirmed update.
ALTER TABLE mg_private.voice_standup_calls
    ADD COLUMN transaction_refs jsonb NOT NULL DEFAULT '{}' CHECK (jsonb_typeof(transaction_refs) = 'object'),
    ADD COLUMN structured_results jsonb NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(structured_results) = 'array');

-- A verified voice answer has an authenticated call, but no fabricated application user.
ALTER TABLE public.ai_clarifications DROP CONSTRAINT ai_clarifications_check;
ALTER TABLE public.ai_clarifications ADD CONSTRAINT clarification_resolution_actor_check
    CHECK ((status = 'resolved') = (resolved_at IS NOT NULL AND answer IS NOT NULL AND
        (resolved_by IS NOT NULL OR coalesce(resolution_source = 'voice_agent', false))));

-- Preserve the existing redaction policy and attribute voice-created changes to their call.
CREATE OR REPLACE FUNCTION mg_private.audit_business_row() RETURNS trigger
    LANGUAGE plpgsql SECURITY DEFINER SET search_path = ''
AS $$
DECLARE
    before_row jsonb;
    after_row jsonb;
    current_row jsonb;
    actor uuid := nullif(current_setting('mg.actor_id', true), '')::uuid;
    voice_call text := nullif(current_setting('mg.voice_call_id', true), '');
    omitted text[] := ARRAY['phone', 'alternate_phone', 'email', 'address', 'site_address', 'notes',
        'receiver_name', 'receiver_phone_number', 'receiver_bank', 'sent_from', 'message', 'utr',
        'transaction_number', 'question', 'answer', 'context', 'original_value', 'suggested_value',
        'resolved_value', 'object_key', 'monthly_salary', 'default_rate'];
BEGIN
    IF TG_OP <> 'INSERT' THEN
        before_row := to_jsonb(OLD) - 'updated_at';
    END IF;
    IF TG_OP <> 'DELETE' THEN
        after_row := to_jsonb(NEW) - 'updated_at';
    END IF;
    IF before_row IS NOT DISTINCT FROM after_row THEN
        RETURN NULL;
    END IF;
    current_row := coalesce(after_row, before_row);
    INSERT INTO public.audit_logs (
        business_id, table_name, record_id, operation, old_values, new_values,
        changed_columns, changed_by, change_source, metadata
    ) VALUES (
        (current_row ->> 'business_id')::uuid, TG_TABLE_SCHEMA || '.' || TG_TABLE_NAME,
        current_row ->> 'id', TG_OP, before_row - omitted, after_row - omitted,
        ARRAY(SELECT key FROM jsonb_object_keys(current_row) AS keys(key)
              WHERE before_row -> key IS DISTINCT FROM after_row -> key ORDER BY key),
        actor, CASE WHEN voice_call IS NOT NULL THEN 'voice_agent'
                    WHEN actor IS NULL THEN 'system' ELSE 'api' END,
        CASE WHEN voice_call IS NOT NULL THEN jsonb_build_object('voice_call_id', voice_call) END
    );
    RETURN NULL;
END;
$$;
