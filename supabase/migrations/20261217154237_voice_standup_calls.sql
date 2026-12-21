CREATE TABLE mg_private.voice_standup_calls (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id uuid NOT NULL REFERENCES public.businesses(id),
    call_date date NOT NULL,
    slot text NOT NULL CHECK (slot IN ('morning', 'evening')),
    app_id text NOT NULL,
    app_version integer NOT NULL CHECK (app_version >= 1),
    status text NOT NULL CHECK (status IN (
        'dispatching', 'submitted', 'unknown', 'connected', 'no_answer', 'busy', 'failed'
    )),
    attempt_id text UNIQUE,
    interaction_id text,
    questions jsonb NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(questions) = 'array'),
    new_clients_due boolean NOT NULL DEFAULT false CHECK (NOT new_clients_due OR slot='evening'),
    new_clients_answer text CHECK (new_clients_answer IS NULL OR new_clients_due),
    summary text,
    answered_count integer NOT NULL DEFAULT 0 CHECK (answered_count BETWEEN 0 AND 5),
    duration_seconds numeric CHECK (duration_seconds >= 0),
    completed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (business_id, call_date, slot)
);
ALTER TABLE mg_private.voice_standup_calls ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON mg_private.voice_standup_calls FROM PUBLIC, anon, authenticated;
