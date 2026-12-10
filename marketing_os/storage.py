import json
import sqlite3
from contextlib import closing

def save_run(path, seed, pages):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, seed TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        db.execute("CREATE TABLE IF NOT EXISTS pages (run_id INTEGER REFERENCES runs(id), url TEXT NOT NULL, sha256 TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(run_id,url))")
        run = db.execute("INSERT INTO runs(seed) VALUES (?)", (seed,)).lastrowid
        db.executemany("INSERT INTO pages VALUES (?,?,?,?)", [(run,p["url"],p["sha256"],json.dumps(p)) for p in pages])
        return run

def load_run(path, run):
    with closing(sqlite3.connect(path)) as db:
        return [json.loads(row[0]) for row in db.execute("SELECT payload FROM pages WHERE run_id=? ORDER BY url", (run,))]
