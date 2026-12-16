CREATE TABLE public.clients (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL REFERENCES public.businesses (id),
    name text NOT NULL CHECK (btrim(name) <> ''),
    phone text,
    alternate_phone text,
    email text,
    address text,
    city text,
    client_type text,
    source text,
    notes text,
    status text NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (business_id, id)
);

CREATE TABLE public.projects (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL REFERENCES public.businesses (id),
    client_id uuid NOT NULL,
    project_name text NOT NULL CHECK (btrim(project_name) <> ''),
    project_code text NOT NULL CHECK (btrim(project_code) <> ''),
    description text,
    project_type text,
    site_address text,
    area text,
    city text,
    location_url text,
    start_date date,
    expected_end_date date,
    actual_end_date date,
    estimated_value numeric(14,2) CHECK (estimated_value >= 0),
    final_value numeric(14,2) CHECK (final_value >= 0),
    status text NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    project_stage text NOT NULL DEFAULT 'planning'
        CHECK (project_stage IN ('planning', 'quotation', 'confirmed', 'in_progress', 'on_hold', 'completed', 'cancelled')),
    notes text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (business_id, client_id) REFERENCES public.clients (business_id, id),
    UNIQUE (business_id, id),
    UNIQUE (business_id, project_code)
);
CREATE INDEX projects_client_idx ON public.projects (business_id, client_id);

CREATE TABLE public.workforce (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL REFERENCES public.businesses (id),
    full_name text NOT NULL CHECK (btrim(full_name) <> ''),
    phone text,
    alternate_phone text,
    address text,
    specialization text,
    notes text,
    workforce_type text NOT NULL CHECK (workforce_type IN ('employee', 'contractor')),
    joining_date date,
    status text NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (business_id, id, workforce_type)
);

CREATE TABLE public.contractor_engagements (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL REFERENCES public.businesses (id),
    project_id uuid NOT NULL,
    workforce_id uuid NOT NULL,
    workforce_type text GENERATED ALWAYS AS ('contractor'::text) STORED,
    agreed_amount numeric(14,2) NOT NULL CHECK (agreed_amount >= 0),
    work_description text,
    status text NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'completed', 'cancelled')),
    notes text,
    start_date date,
    expected_end_date date,
    actual_end_date date,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (business_id, project_id) REFERENCES public.projects (business_id, id),
    FOREIGN KEY (business_id, workforce_id, workforce_type)
        REFERENCES public.workforce (business_id, id, workforce_type),
    UNIQUE (business_id, project_id, workforce_id),
    CHECK (expected_end_date >= start_date),
    CHECK (actual_end_date >= start_date)
);
CREATE INDEX contractor_engagements_workforce_idx ON public.contractor_engagements (business_id, workforce_id);

CREATE TABLE public.audit_logs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid,
    table_name text NOT NULL,
    record_id text NOT NULL,
    operation text NOT NULL CHECK (operation IN ('INSERT', 'UPDATE', 'DELETE')),
    old_values jsonb,
    new_values jsonb,
    changed_columns text[] NOT NULL,
    changed_by uuid,
    change_source text NOT NULL,
    changed_at timestamptz NOT NULL DEFAULT now(),
    metadata jsonb
);
CREATE INDEX audit_logs_business_date_idx ON public.audit_logs (business_id, changed_at DESC);

CREATE SCHEMA mg_private;
REVOKE ALL ON SCHEMA mg_private FROM PUBLIC, anon, authenticated;

CREATE FUNCTION mg_private.audit_business_row() RETURNS trigger
    LANGUAGE plpgsql SECURITY DEFINER SET search_path = ''
AS $$
DECLARE
    before_row jsonb;
    after_row jsonb;
    current_row jsonb;
    actor uuid := nullif(current_setting('mg.actor_id', true), '')::uuid;
    omitted text[] := ARRAY['phone', 'alternate_phone', 'email', 'address', 'site_address', 'notes'];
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
REVOKE ALL ON FUNCTION mg_private.audit_business_row() FROM PUBLIC, anon, authenticated;

DO $$
DECLARE
    relation text;
BEGIN
    FOREACH relation IN ARRAY ARRAY['clients', 'projects', 'workforce', 'contractor_engagements', 'audit_logs']
    LOOP
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', relation);
        EXECUTE format('REVOKE ALL ON public.%I FROM PUBLIC, anon, authenticated', relation);
        EXECUTE format('GRANT SELECT ON public.%I TO authenticated', relation);
        EXECUTE format('CREATE POLICY active_member_read ON public.%I FOR SELECT TO authenticated
            USING (business_id IN (SELECT business_id FROM public.business_members
            WHERE user_id = (SELECT auth.uid()) AND is_active))', relation);
    END LOOP;
    FOREACH relation IN ARRAY ARRAY['clients', 'projects', 'workforce', 'contractor_engagements']
    LOOP
        EXECUTE format('CREATE TRIGGER audit_business_row AFTER INSERT OR UPDATE OR DELETE ON public.%I
            FOR EACH ROW EXECUTE FUNCTION mg_private.audit_business_row()', relation);
    END LOOP;
END $$;
