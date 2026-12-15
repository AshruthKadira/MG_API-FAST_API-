CREATE TABLE public.events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL REFERENCES public.businesses(id),
    client_id uuid,
    project_id uuid,
    created_by uuid DEFAULT nullif(current_setting('mg.actor_id', true),'')::uuid,
    title text NOT NULL CHECK (btrim(title) <> ''),
    description text,
    event_type text NOT NULL,
    event_date timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (business_id,id),
    FOREIGN KEY (business_id,client_id) REFERENCES public.clients(business_id,id),
    FOREIGN KEY (business_id,project_id) REFERENCES public.projects(business_id,id),
    FOREIGN KEY (business_id,project_id,client_id) REFERENCES public.projects(business_id,id,client_id),
    FOREIGN KEY (business_id,created_by) REFERENCES public.business_members(business_id,user_id)
);
CREATE TABLE public.event_participants (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL,
    event_id uuid NOT NULL,
    workforce_id uuid NOT NULL,
    participation_role text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (business_id,event_id) REFERENCES public.events(business_id,id),
    FOREIGN KEY (business_id,workforce_id) REFERENCES public.workforce(business_id,id),
    UNIQUE (event_id,workforce_id)
);
CREATE TABLE public.reminders (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL REFERENCES public.businesses(id),
    client_id uuid, project_id uuid, workforce_id uuid, assigned_to uuid,
    created_by uuid DEFAULT nullif(current_setting('mg.actor_id', true),'')::uuid,
    title text NOT NULL CHECK (btrim(title) <> ''),
    description text,
    priority text NOT NULL CHECK (priority IN ('low','normal','high')),
    status text NOT NULL CHECK (status IN ('pending','completed','cancelled')),
    due_date timestamptz NOT NULL,
    completed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (business_id,client_id) REFERENCES public.clients(business_id,id),
    FOREIGN KEY (business_id,project_id) REFERENCES public.projects(business_id,id),
    FOREIGN KEY (business_id,project_id,client_id) REFERENCES public.projects(business_id,id,client_id),
    FOREIGN KEY (business_id,workforce_id) REFERENCES public.workforce(business_id,id),
    FOREIGN KEY (business_id,assigned_to) REFERENCES public.business_members(business_id,user_id),
    FOREIGN KEY (business_id,created_by) REFERENCES public.business_members(business_id,user_id)
);
CREATE TRIGGER set_reminder_completion BEFORE INSERT OR UPDATE ON public.reminders
    FOR EACH ROW EXECUTE FUNCTION mg_private.set_milestone_completion();

ALTER TABLE public.transactions_live ADD UNIQUE (business_id,id);
CREATE TABLE mg_private.file_jobs (
    object_key text PRIMARY KEY,
    payload bytea,
    action text NOT NULL CHECK (action IN ('upload','delete')),
    attempts integer NOT NULL DEFAULT 0,
    retry_at timestamptz NOT NULL DEFAULT now(),
    CHECK ((action = 'upload') = (payload IS NOT NULL))
);
CREATE TABLE public.documents (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL REFERENCES public.businesses(id),
    client_id uuid,
    project_id uuid,
    document_type text NOT NULL,
    FOREIGN KEY (business_id,client_id) REFERENCES public.clients(business_id,id),
    FOREIGN KEY (business_id,project_id) REFERENCES public.projects(business_id,id),
    FOREIGN KEY (business_id,project_id,client_id) REFERENCES public.projects(business_id,id,client_id),
    file_name text NOT NULL,
    content_type text NOT NULL,
    size_bytes bigint NOT NULL CHECK (size_bytes >= 0),
    object_key text NOT NULL UNIQUE,
    uploaded_by uuid REFERENCES public.user_profiles(id) DEFAULT nullif(current_setting('mg.actor_id', true),'')::uuid,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE public.transaction_attachments (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL REFERENCES public.businesses(id),
    transaction_id integer NOT NULL,
    FOREIGN KEY (business_id,transaction_id) REFERENCES public.transactions_live(business_id,id),
    file_name text NOT NULL,
    content_type text NOT NULL,
    size_bytes bigint NOT NULL CHECK (size_bytes >= 0),
    object_key text NOT NULL UNIQUE,
    uploaded_by uuid REFERENCES public.user_profiles(id) DEFAULT nullif(current_setting('mg.actor_id', true),'')::uuid,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

DO $$
DECLARE relation text;
BEGIN
    FOREACH relation IN ARRAY ARRAY['events', 'event_participants', 'reminders', 'documents', 'transaction_attachments'] LOOP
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
