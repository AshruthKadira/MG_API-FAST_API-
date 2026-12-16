CREATE TABLE public.businesses (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name text NOT NULL CHECK (btrim(name) <> ''),
    phone text,
    email text,
    address text,
    gst_number text,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.user_profiles (
    id uuid PRIMARY KEY REFERENCES auth.users (id) ON DELETE RESTRICT,
    full_name text NOT NULL CHECK (btrim(full_name) <> ''),
    phone text,
    avatar_url text,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.business_members (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL REFERENCES public.businesses (id) ON DELETE RESTRICT,
    user_id uuid NOT NULL REFERENCES public.user_profiles (id) ON DELETE RESTRICT,
    role text NOT NULL CHECK (role IN ('owner', 'admin')),
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (business_id, user_id)
);

CREATE INDEX business_members_user_id_idx ON public.business_members (user_id);

ALTER TABLE public.businesses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.business_members ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON public.businesses, public.user_profiles, public.business_members
    FROM PUBLIC, anon, authenticated;
GRANT SELECT ON public.businesses, public.user_profiles, public.business_members
    TO authenticated;

CREATE POLICY own_profile ON public.user_profiles FOR SELECT TO authenticated
    USING (id = (SELECT auth.uid()));

CREATE POLICY own_active_memberships ON public.business_members FOR SELECT TO authenticated
    USING (user_id = (SELECT auth.uid()) AND is_active);

CREATE POLICY active_member_businesses ON public.businesses FOR SELECT TO authenticated
    USING (EXISTS (
        SELECT 1 FROM public.business_members
        WHERE business_id = businesses.id AND user_id = (SELECT auth.uid()) AND is_active
    ));
