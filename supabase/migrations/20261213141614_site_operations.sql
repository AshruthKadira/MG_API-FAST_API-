-- Enforce one typed profile for every worker, including existing directory entries.
ALTER TABLE public.workforce ADD UNIQUE (business_id, id);
ALTER TABLE public.workforce ADD UNIQUE (business_id, id, workforce_type, status);

CREATE TABLE public.employee_details (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL,
    workforce_id uuid NOT NULL UNIQUE,
    workforce_type text GENERATED ALWAYS AS ('employee'::text) STORED,
    status text NOT NULL CHECK (status IN ('active','inactive')),
    designation text,
    monthly_salary numeric(14,2) CHECK (monthly_salary >= 0),
    employment_start_date date,
    notes text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (business_id, workforce_id, workforce_type, status)
        REFERENCES public.workforce (business_id, id, workforce_type, status)
        ON DELETE CASCADE DEFERRABLE INITIALLY DEFERRED
);
INSERT INTO public.employee_details (business_id, workforce_id, status)
    SELECT business_id, id, status FROM public.workforce WHERE workforce_type = 'employee';
ALTER TABLE public.workforce ADD COLUMN employee_profile uuid GENERATED ALWAYS AS
    (CASE WHEN workforce_type = 'employee' THEN id END) STORED,
    ADD FOREIGN KEY (employee_profile) REFERENCES public.employee_details (workforce_id)
    DEFERRABLE INITIALLY DEFERRED;

CREATE TABLE public.contractor_details (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL,
    workforce_id uuid NOT NULL UNIQUE,
    workforce_type text GENERATED ALWAYS AS ('contractor'::text) STORED,
    status text NOT NULL CHECK (status IN ('active','inactive')),
    work_category text,
    payment_basis text CHECK (payment_basis IN ('per_project','per_day','per_unit','fixed_amount')),
    default_rate numeric(14,2) CHECK (default_rate >= 0),
    notes text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (business_id, workforce_id, workforce_type, status)
        REFERENCES public.workforce (business_id, id, workforce_type, status)
        ON DELETE CASCADE DEFERRABLE INITIALLY DEFERRED
);
INSERT INTO public.contractor_details (business_id, workforce_id, status)
    SELECT business_id, id, status FROM public.workforce WHERE workforce_type = 'contractor';
ALTER TABLE public.workforce ADD COLUMN contractor_profile uuid GENERATED ALWAYS AS
    (CASE WHEN workforce_type = 'contractor' THEN id END) STORED,
    ADD FOREIGN KEY (contractor_profile) REFERENCES public.contractor_details (workforce_id)
    DEFERRABLE INITIALLY DEFERRED;

CREATE FUNCTION mg_private.sync_workforce_profile() RETURNS trigger LANGUAGE plpgsql SET search_path = '' AS $$
BEGIN
    IF TG_OP = 'UPDATE' AND OLD.workforce_type <> NEW.workforce_type THEN
        IF OLD.workforce_type = 'employee' THEN
            DELETE FROM public.employee_details WHERE workforce_id=NEW.id
                AND num_nonnulls(designation, monthly_salary, employment_start_date, notes)=0;
        ELSE
            DELETE FROM public.contractor_details WHERE workforce_id=NEW.id
                AND num_nonnulls(work_category, payment_basis, default_rate, notes)=0;
        END IF;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'Cannot discard a populated workforce profile' USING ERRCODE='23514';
        END IF;
    END IF;
    IF NEW.workforce_type = 'employee' THEN
        INSERT INTO public.employee_details (business_id, workforce_id, status)
            VALUES (NEW.business_id, NEW.id, NEW.status)
            ON CONFLICT (workforce_id) DO UPDATE SET status = EXCLUDED.status, updated_at = now()
            WHERE employee_details.status <> EXCLUDED.status;
    ELSE
        INSERT INTO public.contractor_details (business_id, workforce_id, status)
            VALUES (NEW.business_id, NEW.id, NEW.status)
            ON CONFLICT (workforce_id) DO UPDATE SET status = EXCLUDED.status, updated_at = now()
            WHERE contractor_details.status <> EXCLUDED.status;
    END IF;
    RETURN NULL;
END $$;
CREATE TRIGGER sync_workforce_profile AFTER INSERT OR UPDATE OF status, workforce_type ON public.workforce
    FOR EACH ROW EXECUTE FUNCTION mg_private.sync_workforce_profile();

CREATE TABLE public.workforce_aliases (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL,
    workforce_id uuid NOT NULL,
    alias text NOT NULL CHECK (btrim(alias) <> ''),
    is_verified boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (business_id, workforce_id) REFERENCES public.workforce (business_id, id)
);
CREATE UNIQUE INDEX workforce_alias_name ON public.workforce_aliases (business_id, workforce_id, lower(btrim(alias)));

CREATE TABLE public.project_assignments (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL,
    project_id uuid NOT NULL,
    workforce_id uuid NOT NULL,
    role text NOT NULL CHECK (btrim(role) <> ''),
    assigned_date date NOT NULL,
    end_date date CHECK (end_date >= assigned_date),
    status text NOT NULL CHECK (status IN ('assigned','active','completed','cancelled')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (business_id, project_id) REFERENCES public.projects (business_id,id),
    FOREIGN KEY (business_id, workforce_id) REFERENCES public.workforce (business_id,id)
);
CREATE INDEX project_assignments_site ON public.project_assignments (business_id, project_id);
CREATE INDEX project_assignments_worker ON public.project_assignments (business_id, workforce_id);

CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE TABLE public.workforce_attendance (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL REFERENCES public.businesses(id),
    workforce_id uuid NOT NULL,
    project_id uuid,
    attendance_date date NOT NULL,
    check_in timestamptz,
    check_out timestamptz,
    status text NOT NULL CHECK (status IN ('present','absent','half_day','leave','holiday')),
    break_minutes integer NOT NULL DEFAULT 0 CHECK (break_minutes >= 0),
    notes text,
    recorded_by uuid REFERENCES public.user_profiles(id) DEFAULT nullif(current_setting('mg.actor_id', true),'')::uuid,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (business_id, workforce_id) REFERENCES public.workforce (business_id,id),
    FOREIGN KEY (business_id, project_id) REFERENCES public.projects (business_id,id),
    CHECK (status NOT IN ('present','half_day') OR project_id IS NOT NULL),
    CHECK (check_in IS NULL OR (status IN ('present','half_day')
        AND (check_in AT TIME ZONE 'Asia/Kolkata')::date = attendance_date)),
    CHECK (check_out IS NULL OR (check_in IS NOT NULL AND check_out > check_in)),
    CHECK (break_minutes = 0 OR (check_out IS NOT NULL
        AND check_out - check_in >= break_minutes * interval '1 minute')),
    EXCLUDE USING gist (workforce_id WITH =, tstzrange(
        coalesce(check_in, attendance_date::timestamp AT TIME ZONE 'Asia/Kolkata'),
        CASE WHEN check_in IS NULL THEN (attendance_date + 1)::timestamp AT TIME ZONE 'Asia/Kolkata'
             ELSE check_out END, '[)') WITH &&)
);
CREATE INDEX attendance_worker_day ON public.workforce_attendance (business_id, workforce_id, attendance_date);
CREATE INDEX attendance_site_day ON public.workforce_attendance (business_id, project_id, attendance_date);

DO $$
DECLARE relation text;
BEGIN
    FOREACH relation IN ARRAY ARRAY['employee_details', 'contractor_details', 'workforce_aliases', 'project_assignments', 'workforce_attendance'] LOOP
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
