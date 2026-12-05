-- Daroona database initialization
-- Run in medicine_db as a database administrator.
-- Create the application role medicine beforehand, with a private password.
-- The two knowledge-base table definitions are reconstructed from the crawler
-- and retrieval code; compare with your existing schema before publishing.
BEGIN;

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS medicines (
    id SERIAL PRIMARY KEY,
    name_fa TEXT NOT NULL,
    source_url TEXT NOT NULL UNIQUE,
    content TEXT NOT NULL,
    crawled_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS medicine_chunks (
    id BIGSERIAL PRIMARY KEY,
    medicine_id INTEGER NOT NULL REFERENCES medicines(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    embedding vector(768),
    UNIQUE (medicine_id, chunk_index)
);

CREATE INDEX IF NOT EXISTS idx_medicine_chunks_medicine_id
ON medicine_chunks(medicine_id);

CREATE INDEX IF NOT EXISTS idx_medicine_chunks_embedding_hnsw
ON medicine_chunks USING hnsw (embedding vector_cosine_ops);

GRANT USAGE ON SCHEMA public TO medicine;
GRANT SELECT, INSERT, UPDATE, DELETE ON medicines, medicine_chunks TO medicine;
-- Grant access to the actual owned ID sequences (if present).
DO $$
DECLARE
    seq text;
BEGIN
    FOR seq IN SELECT pg_get_serial_sequence(t, 'id')
               FROM (VALUES ('medicines'), ('medicine_chunks')) AS tables(t)
    LOOP
        IF seq IS NOT NULL THEN
            EXECUTE format('GRANT USAGE, SELECT ON SEQUENCE %s TO medicine', seq);
        END IF;
    END LOOP;
END $$;

CREATE TABLE IF NOT EXISTS chats (
    id BIGSERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL DEFAULT 'گفتگوی جدید',
    medicine_id INTEGER REFERENCES medicines(id)
        ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);


CREATE TABLE IF NOT EXISTS chat_messages (
    id BIGSERIAL PRIMARY KEY,

    chat_id BIGINT NOT NULL
        REFERENCES chats(id)
        ON DELETE CASCADE,

    role VARCHAR(20) NOT NULL
        CHECK (role IN ('user', 'assistant')),

    content TEXT NOT NULL DEFAULT '',

    image_data BYTEA,

    sources JSONB NOT NULL DEFAULT '[]'::jsonb,

    created_at TIMESTAMPTZ DEFAULT NOW()
);


CREATE INDEX IF NOT EXISTS idx_chat_messages_chat_id
ON chat_messages(chat_id, id);


CREATE INDEX IF NOT EXISTS idx_chats_updated_at
ON chats(updated_at DESC);


GRANT SELECT, INSERT, UPDATE, DELETE
ON chats, chat_messages TO medicine;

GRANT USAGE, SELECT
ON SEQUENCE chats_id_seq, chat_messages_id_seq
TO medicine;

CREATE TABLE IF NOT EXISTS medication_schedules (
 id BIGSERIAL PRIMARY KEY,
 medicine_name TEXT NOT NULL,
 prescribed_dose TEXT NOT NULL,
 timezone TEXT NOT NULL,
 start_date DATE NOT NULL,
 end_date DATE NOT NULL CHECK (end_date >= start_date),
 daily_times TIME[] NOT NULL,
 active BOOLEAN NOT NULL DEFAULT TRUE,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS medication_reminders (
 id BIGSERIAL PRIMARY KEY,
 schedule_id BIGINT NOT NULL REFERENCES medication_schedules(id) ON DELETE CASCADE,
 due_at TIMESTAMPTZ NOT NULL,
 notified_at TIMESTAMPTZ,
 taken_at TIMESTAMPTZ,
 UNIQUE(schedule_id, due_at)
);
CREATE INDEX IF NOT EXISTS medication_reminders_due_idx ON medication_reminders(due_at) WHERE notified_at IS NULL AND taken_at IS NULL;
CREATE TABLE IF NOT EXISTS medication_worker_status (
 id INTEGER PRIMARY KEY CHECK(id=1),
 last_seen TIMESTAMPTZ NOT NULL
);
-- If using an administrator account, grant privileges to your actual app role:
GRANT SELECT, INSERT, UPDATE, DELETE ON medication_schedules, medication_reminders, medication_worker_status TO medicine;
GRANT USAGE, SELECT ON SEQUENCE medication_schedules_id_seq, medication_reminders_id_seq TO medicine;

COMMIT;
