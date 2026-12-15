CREATE TABLE public.transaction_categories (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL REFERENCES public.businesses(id),
    name text NOT NULL CHECK (btrim(name) <> ''),
    description text,
    transaction_type text NOT NULL CHECK (transaction_type IN ('money_in','money_out')),
    requires_client boolean NOT NULL DEFAULT false,
    requires_project boolean NOT NULL DEFAULT false,
    requires_workforce boolean NOT NULL DEFAULT false,
    requires_vendor boolean NOT NULL DEFAULT false,
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (business_id,id,transaction_type)
);
CREATE UNIQUE INDEX category_name_direction ON public.transaction_categories
    (business_id,transaction_type,lower(btrim(name)));
ALTER TABLE public.projects ADD UNIQUE (business_id,id,client_id);
ALTER TABLE public.transactions_live
    ADD COLUMN business_id uuid REFERENCES public.businesses(id),
    ADD COLUMN client_id uuid,
    ADD COLUMN project_id uuid,
    ADD COLUMN workforce_id uuid,
    ADD COLUMN vendor_id uuid,
    ADD COLUMN category_id uuid,
    ADD COLUMN transaction_type text CHECK (transaction_type IN ('money_in','money_out')),
    ADD COLUMN description text,
    ADD COLUMN payment_method text,
    ADD COLUMN source text,
    ADD COLUMN context_status text NOT NULL DEFAULT 'pending',
    ADD COLUMN classification_method text,
    ADD COLUMN classification_confidence jsonb,
    ADD COLUMN classified_at timestamptz,
    ADD COLUMN verified_by uuid,
    ADD COLUMN verified_at timestamptz,
    ADD COLUMN notes text,
    ADD COLUMN created_by uuid,
    ADD COLUMN updated_at timestamptz,
    ADD CHECK (business_id IS NOT NULL OR
        num_nonnulls(client_id, project_id, workforce_id, vendor_id, category_id, verified_by, created_by) = 0),
    ADD CHECK (category_id IS NULL OR transaction_type IS NOT NULL),
    ADD CHECK (project_id IS NULL OR client_id IS NOT NULL),
    ADD FOREIGN KEY (business_id,client_id) REFERENCES public.clients(business_id,id),
    ADD FOREIGN KEY (business_id,project_id,client_id) REFERENCES public.projects(business_id,id,client_id),
    ADD FOREIGN KEY (business_id,workforce_id) REFERENCES public.workforce(business_id,id),
    ADD FOREIGN KEY (business_id,vendor_id) REFERENCES public.vendors(business_id,id),
    ADD FOREIGN KEY (business_id,category_id,transaction_type)
        REFERENCES public.transaction_categories(business_id,id,transaction_type),
    ADD FOREIGN KEY (business_id,verified_by) REFERENCES public.business_members(business_id,user_id),
    ADD FOREIGN KEY (business_id,created_by) REFERENCES public.business_members(business_id,user_id);

-- All operational ledger access goes through the authenticated backend.
ALTER TABLE public.transactions_live ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.transactions_live FROM PUBLIC, anon, authenticated;
CREATE INDEX ledger_review_queue ON public.transactions_live (business_id,context_status,id DESC);
CREATE INDEX ledger_category ON public.transactions_live (business_id,category_id);

CREATE FUNCTION mg_private.validate_ledger_context() RETURNS trigger LANGUAGE plpgsql SET search_path = '' AS $$
DECLARE
    category public.transaction_categories;
    project_client uuid;
BEGIN
    IF NEW.project_id IS NOT NULL THEN
        SELECT client_id INTO STRICT project_client FROM public.projects
            WHERE business_id = NEW.business_id AND id = NEW.project_id FOR KEY SHARE;
        IF NEW.client_id IS NOT NULL AND NEW.client_id <> project_client THEN
            RAISE EXCEPTION 'Project and client disagree' USING ERRCODE='23514';
        END IF;
        NEW.client_id := project_client;
    END IF;
    IF NEW.category_id IS NULL THEN
        NEW.context_status := CASE WHEN num_nonnulls(NEW.client_id,NEW.workforce_id,NEW.vendor_id,
            NEW.transaction_type) > 0 THEN 'partial' ELSE 'pending' END;
    ELSE
        SELECT * INTO STRICT category FROM public.transaction_categories
            WHERE business_id = NEW.business_id AND id = NEW.category_id FOR SHARE;
        IF NOT category.is_active AND (TG_OP = 'INSERT' OR NEW.category_id IS DISTINCT FROM OLD.category_id) THEN
            RAISE EXCEPTION 'Category is inactive' USING ERRCODE='23514';
        END IF;
        IF NEW.transaction_type IS NULL THEN NEW.transaction_type := category.transaction_type; END IF;
        NEW.context_status := CASE WHEN
            (category.requires_client AND NEW.client_id IS NULL) OR
            (category.requires_project AND NEW.project_id IS NULL) OR
            (category.requires_workforce AND NEW.workforce_id IS NULL) OR
            (category.requires_vendor AND NEW.vendor_id IS NULL)
            THEN 'partial' ELSE 'complete' END;
    END IF;
    NEW.updated_at := now();
    RETURN NEW;
EXCEPTION WHEN NO_DATA_FOUND THEN
    RAISE EXCEPTION 'Invalid related record' USING ERRCODE='23503';
END $$;
CREATE TRIGGER validate_ledger_context BEFORE INSERT OR UPDATE ON public.transactions_live
    FOR EACH ROW EXECUTE FUNCTION mg_private.validate_ledger_context();

CREATE FUNCTION mg_private.refresh_category_requirements() RETURNS trigger LANGUAGE plpgsql SET search_path = '' AS $$
BEGIN
    UPDATE public.transactions_live SET category_id = NEW.id
        WHERE business_id = NEW.business_id AND category_id = NEW.id;
    RETURN NULL;
END $$;
CREATE TRIGGER refresh_category_requirements AFTER UPDATE ON public.transaction_categories FOR EACH ROW
    WHEN ((OLD.requires_client, OLD.requires_project, OLD.requires_workforce, OLD.requires_vendor)
       IS DISTINCT FROM (NEW.requires_client, NEW.requires_project, NEW.requires_workforce, NEW.requires_vendor))
    EXECUTE FUNCTION mg_private.refresh_category_requirements();

DO $$
DECLARE relation text;
BEGIN
    FOREACH relation IN ARRAY ARRAY['transaction_categories'] LOOP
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
CREATE TABLE mg_private.ledger_question_jobs (
    transaction_id integer PRIMARY KEY REFERENCES public.transactions_live(id) ON DELETE CASCADE,
    queued_at timestamptz NOT NULL DEFAULT now()
);
CREATE FUNCTION mg_private.queue_ledger_questions() RETURNS trigger LANGUAGE plpgsql SET search_path = '' AS $$
BEGIN
    INSERT INTO mg_private.ledger_question_jobs(transaction_id) VALUES (NEW.id)
        ON CONFLICT (transaction_id) DO UPDATE SET queued_at=now();
    RETURN NULL;
END $$;
CREATE TRIGGER queue_ledger_questions AFTER INSERT OR UPDATE ON public.transactions_live FOR EACH ROW
    WHEN (NEW.business_id IS NOT NULL) EXECUTE FUNCTION mg_private.queue_ledger_questions();

CREATE TRIGGER audit_business_row AFTER INSERT OR UPDATE OR DELETE ON public.transactions_live
    FOR EACH ROW EXECUTE FUNCTION mg_private.audit_business_row();
