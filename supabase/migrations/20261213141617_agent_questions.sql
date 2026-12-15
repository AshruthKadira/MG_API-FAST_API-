CREATE OR REPLACE FUNCTION mg_private.audit_business_row() RETURNS trigger
    LANGUAGE plpgsql SECURITY DEFINER SET search_path = ''
AS $$
DECLARE
    before_row jsonb;
    after_row jsonb;
    current_row jsonb;
    actor uuid := nullif(current_setting('mg.actor_id', true), '')::uuid;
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
        changed_columns, changed_by, change_source
    ) VALUES (
        (current_row ->> 'business_id')::uuid, TG_TABLE_SCHEMA || '.' || TG_TABLE_NAME,
        current_row ->> 'id', TG_OP, before_row - omitted, after_row - omitted,
        ARRAY(SELECT key FROM jsonb_object_keys(current_row) AS keys(key)
              WHERE before_row -> key IS DISTINCT FROM after_row -> key ORDER BY key),
        actor, CASE WHEN actor IS NULL THEN 'system' ELSE 'api' END
    );
    RETURN NULL;
END;
$$;

CREATE TABLE public.ai_clarifications (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL REFERENCES public.businesses(id),
    entity_type text NOT NULL,
    entity_id text NOT NULL,
    field_name text NOT NULL,
    question text NOT NULL CHECK (btrim(question) <> ''),
    answer text,
    context jsonb NOT NULL DEFAULT '{}',
    original_value jsonb,
    suggested_value jsonb,
    resolved_value jsonb,
    confidence_score numeric CHECK (confidence_score BETWEEN 0 AND 1),
    agent_name text NOT NULL CHECK (btrim(agent_name) <> ''),
    priority text NOT NULL CHECK (priority IN ('low','normal','high')),
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','resolved','superseded')),
    assigned_to uuid,
    resolved_by uuid,
    resolution_source text,
    created_at timestamptz NOT NULL DEFAULT now(),
    resolved_at timestamptz,
    updated_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (business_id, assigned_to) REFERENCES public.business_members (business_id,user_id),
    FOREIGN KEY (business_id, resolved_by) REFERENCES public.business_members (business_id,user_id),
    CHECK ((status = 'resolved') = (resolved_at IS NOT NULL AND resolved_by IS NOT NULL AND answer IS NOT NULL))
);
CREATE UNIQUE INDEX clarification_open_field ON public.ai_clarifications
    (business_id,entity_type,entity_id,field_name) WHERE status = 'pending';
CREATE INDEX clarification_queue ON public.ai_clarifications (business_id,status,created_at,id);

DO $$
DECLARE relation text;
BEGIN
    FOREACH relation IN ARRAY ARRAY['ai_clarifications'] LOOP
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', relation);
        EXECUTE format('REVOKE ALL ON public.%I FROM PUBLIC, anon, authenticated', relation);
        EXECUTE format('GRANT SELECT ON public.%I TO authenticated', relation);
        EXECUTE format('CREATE POLICY active_member_read ON public.%I FOR SELECT TO authenticated
            USING (business_id IN (SELECT business_id FROM public.business_members
            WHERE user_id = (SELECT auth.uid()) AND is_active))', relation);
        EXECUTE format('CREATE TRIGGER audit_business_row AFTER INSERT OR UPDATE OR DELETE ON public.%I
            FOR EACH ROW EXECUTE FUNCTION mg_private.audit_business_row()', relation);
    END LOOP;
END $$;
