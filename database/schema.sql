BEGIN;
CREATE SCHEMA IF NOT EXISTS hsp_v2;
REVOKE ALL ON SCHEMA hsp_v2 FROM PUBLIC, anon, authenticated;
CREATE TABLE IF NOT EXISTS hsp_v2.participants (
    pid TEXT PRIMARY KEY,
    sid TEXT NOT NULL UNIQUE,
    payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS hsp_v2.audio (
    session_id TEXT,
    turn INTEGER,
    mime TEXT,
    recording BYTEA,
    PRIMARY KEY (session_id, turn)
);
REVOKE ALL ON ALL TABLES IN SCHEMA hsp_v2 FROM PUBLIC, anon, authenticated;
ALTER TABLE hsp_v2.participants ENABLE ROW LEVEL SECURITY;
ALTER TABLE hsp_v2.audio ENABLE ROW LEVEL SECURITY;
COMMIT;
SELECT table_name FROM information_schema.tables
WHERE table_schema = 'hsp_v2' ORDER BY table_name;
