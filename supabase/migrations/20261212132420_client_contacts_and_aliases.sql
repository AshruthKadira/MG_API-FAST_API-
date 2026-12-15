CREATE TABLE public.client_contacts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL,
    client_id uuid NOT NULL,
    name text NOT NULL CHECK (btrim(name) <> ''),
    relationship text,
    phone text,
    email text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (business_id, client_id) REFERENCES public.clients (business_id, id)
);
CREATE INDEX client_contacts_client_idx ON public.client_contacts (business_id, client_id);

CREATE TABLE public.client_aliases (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL,
    client_id uuid NOT NULL,
    alias text NOT NULL CHECK (btrim(alias) <> ''),
    is_verified boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (business_id, client_id) REFERENCES public.clients (business_id, id)
);
CREATE UNIQUE INDEX client_aliases_client_alias_idx
    ON public.client_aliases (business_id, client_id, lower(btrim(alias)));

DO $$
DECLARE
    relation text;
BEGIN
    FOREACH relation IN ARRAY ARRAY['client_contacts', 'client_aliases']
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
