-- Reconstruct the legacy ledger from context.md for a fresh local database.
-- The shared application migrations add business context and policies.
CREATE TABLE public.transactions_live (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_of_transaction timestamp,
    receiver_name text,
    receiver_bank text,
    message text,
    transaction_number text,
    sent_from text,
    utr text,
    receiver_phone_number text,
    amount numeric,
    upi_method text,
    confidence numeric,
    created_at timestamp DEFAULT CURRENT_TIMESTAMP
);
