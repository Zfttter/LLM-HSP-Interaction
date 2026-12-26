"""One record per participant. PostgreSQL for deployment, isolated SQLite preview."""
from contextlib import contextmanager
import sqlite3
import json
import uuid
import time
from app.config import PREVIEW, LOCAL, DB_URL

def now():
    return round(time.time(), 3)

@contextmanager
def connection(write=False):
    if PREVIEW:
        db = sqlite3.connect(LOCAL / "demo.sqlite3", timeout=15)
        db.row_factory = sqlite3.Row
    else:
        import psycopg
        from psycopg.rows import dict_row
        db = psycopg.connect(DB_URL, row_factory=dict_row, prepare_threshold=None, connect_timeout=12)
    try:
        if PREVIEW and write:
            db.execute("BEGIN IMMEDIATE")
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

def sql(db, stmt, args=()):
    return db.execute(stmt if PREVIEW else stmt.replace("?", "%s"), args)

def init():
    with connection(True) as db:
        if not PREVIEW:
            db.execute("CREATE SCHEMA IF NOT EXISTS hsp_v2")
            db.execute("REVOKE ALL ON SCHEMA hsp_v2 FROM PUBLIC")
        db.execute(f"""CREATE TABLE IF NOT EXISTS {TABLE} (
            pid TEXT PRIMARY KEY, sid TEXT NOT NULL UNIQUE, payload TEXT NOT NULL)""")
        db.execute(f"""CREATE TABLE IF NOT EXISTS {AUDIO} (
            session_id TEXT, turn INTEGER, mime TEXT, recording BYTEA,
            PRIMARY KEY (session_id, turn))""")

TABLE = "participants" if PREVIEW else "hsp_v2.participants"
AUDIO = "audio" if PREVIEW else "hsp_v2.audio"

def unpack(row):
    if row:
        return dict(json.loads(row["payload"]), pid=row["pid"], sid=row["sid"])

def get(pid):
    with connection() as db:
        return unpack(sql(db, f"SELECT * FROM {TABLE} WHERE pid=?", (pid,)).fetchone())

def save(db, p):
    state = {key:value for key,value in p.items() if key not in ("pid","sid")}
    sql(db, f"UPDATE {TABLE} SET payload=? WHERE pid=?", (json.dumps(state), p["pid"]))

def rows(db, lock=False):
    tail = " FOR UPDATE" if lock and not PREVIEW else ""
    records = (unpack(row) for row in db.execute(f"SELECT * FROM {TABLE} ORDER BY sid" + tail))
    return [p for p in records if not p.get("technical_test")]

@contextmanager
def edit(pid, create=False):
    with connection(True) as db:
        if create:
            sql(db, f"INSERT INTO {TABLE}(pid,sid,payload) VALUES (?,?,?) ON CONFLICT(pid) DO NOTHING",
                (pid, uuid.uuid4().hex, "{}"))
        lock = "" if PREVIEW else " FOR UPDATE"
        p = unpack(sql(db, f"SELECT * FROM {TABLE} WHERE pid=?" + lock, (pid,)).fetchone())
        yield p, db
        if p:
            save(db,p)

