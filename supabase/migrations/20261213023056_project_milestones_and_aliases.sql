CREATE TABLE public.project_milestones (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL,
    project_id uuid NOT NULL,
    title text NOT NULL CHECK (btrim(title) <> ''),
    description text,
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'in_progress', 'completed', 'cancelled')),
    due_date date,
    completed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (business_id, project_id) REFERENCES public.projects (business_id, id),
    CHECK ((status = 'completed') = (completed_at IS NOT NULL))
);
CREATE INDEX project_milestones_project_idx ON public.project_milestones (business_id, project_id, due_date);

CREATE TABLE public.project_aliases (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL,
    project_id uuid NOT NULL,
    alias text NOT NULL CHECK (btrim(alias) <> ''),
    alias_type text NOT NULL DEFAULT 'nickname'
        CHECK (alias_type IN ('nickname', 'location', 'historical_code')),
    is_verified boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (business_id, project_id) REFERENCES public.projects (business_id, id)
);
CREATE UNIQUE INDEX project_aliases_project_alias_idx
    ON public.project_aliases (business_id, project_id, lower(btrim(alias)));

CREATE FUNCTION mg_private.set_milestone_completion() RETURNS trigger
    LANGUAGE plpgsql SET search_path = ''
AS $$
BEGIN
    IF NEW.status <> 'completed' THEN
        NEW.completed_at := NULL;
    ELSIF TG_OP = 'UPDATE' AND OLD.status = 'completed' THEN
        NEW.completed_at := OLD.completed_at;
    ELSE
        NEW.completed_at := now();
    END IF;
    RETURN NEW;
END;
$$;
REVOKE ALL ON FUNCTION mg_private.set_milestone_completion() FROM PUBLIC, anon, authenticated;

CREATE TRIGGER set_milestone_completion BEFORE INSERT OR UPDATE ON public.project_milestones
    FOR EACH ROW EXECUTE FUNCTION mg_private.set_milestone_completion();

DO $$
DECLARE
    relation text;
BEGIN
    FOREACH relation IN ARRAY ARRAY['project_milestones', 'project_aliases']
    LOOP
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
