\set ON_ERROR_STOP on
BEGIN;

-- Stand-ins for the Supabase Auth schema and roles in disposable PostgreSQL.
CREATE SCHEMA auth;
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        CREATE ROLE anon NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        CREATE ROLE authenticated NOLOGIN;
    END IF;
END $$;
CREATE TABLE auth.users (id uuid PRIMARY KEY);
CREATE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS
    $$ SELECT current_setting('request.jwt.claim.sub', true)::uuid $$;
GRANT USAGE ON SCHEMA auth TO authenticated;
\ir ../../supabase/migrations/20261212123840_business_membership.sql

INSERT INTO auth.users VALUES
    ('10000000-0000-0000-0000-000000000001'),
    ('10000000-0000-0000-0000-000000000002');
INSERT INTO public.user_profiles (id, full_name)
    SELECT id, 'Synthetic User' FROM auth.users;
INSERT INTO public.businesses (id, name) VALUES
    ('20000000-0000-0000-0000-000000000001', 'Synthetic A'),
    ('20000000-0000-0000-0000-000000000002', 'Synthetic B');
INSERT INTO public.business_members (business_id, user_id, role, is_active) VALUES
    ('20000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000001', 'admin', true),
    ('20000000-0000-0000-0000-000000000002', '10000000-0000-0000-0000-000000000001', 'admin', false),
    ('20000000-0000-0000-0000-000000000002', '10000000-0000-0000-0000-000000000002', 'owner', true);

DO $$
BEGIN
    BEGIN
        UPDATE public.business_members SET role = 'staff';
        RAISE EXCEPTION 'Unsupported membership role was allowed';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;
    BEGIN
        INSERT INTO public.business_members (business_id, user_id, role)
        SELECT business_id, user_id, role FROM public.business_members LIMIT 1;
        RAISE EXCEPTION 'Duplicate membership was allowed';
    EXCEPTION WHEN unique_violation THEN
        NULL;
    END;
    BEGIN
        INSERT INTO public.user_profiles (id, full_name) VALUES (gen_random_uuid(), 'Orphan Profile');
        RAISE EXCEPTION 'Profile without an Auth user was allowed';
    EXCEPTION WHEN foreign_key_violation THEN
        NULL;
    END;
END $$;

SET LOCAL ROLE authenticated;
SET LOCAL request.jwt.claim.sub = '10000000-0000-0000-0000-000000000001';
DO $$
BEGIN
    IF (SELECT array_agg(name) FROM public.businesses) IS DISTINCT FROM ARRAY['Synthetic A']
        OR (SELECT count(*) FROM public.business_members) <> 1
        OR (SELECT count(*) FROM public.user_profiles) <> 1
    THEN
        RAISE EXCEPTION 'Active member isolation failed';
    END IF;
    BEGIN
        UPDATE public.business_members SET role = 'owner';
        RAISE EXCEPTION 'Self-promotion was allowed';
    EXCEPTION WHEN insufficient_privilege THEN
        NULL;
    END;
END $$;

SET LOCAL request.jwt.claim.sub = '10000000-0000-0000-0000-000000000003';
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM public.businesses) OR EXISTS (SELECT 1 FROM public.business_members)
        OR EXISTS (SELECT 1 FROM public.user_profiles)
    THEN
        RAISE EXCEPTION 'Non-member can see business data';
    END IF;
END $$;

RESET ROLE;
SET LOCAL ROLE anon;
DO $$
BEGIN
    BEGIN
        PERFORM 1 FROM public.businesses;
        RAISE EXCEPTION 'Anonymous read was allowed';
    EXCEPTION WHEN insufficient_privilege THEN
        NULL;
    END;
END $$;

ROLLBACK;
