"""Persistent review decisions, not execution permissions."""
import hashlib
import json
import sqlite3
from contextlib import closing

def register(path, proposal):
    if proposal.get("approval_required") is not True:
        raise ValueError("Approval required")
    payload=json.dumps(proposal,sort_keys=True,allow_nan=False)
    key=hashlib.sha256(payload.encode()).hexdigest()
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS approvals (id TEXT PRIMARY KEY, payload TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', reviewer TEXT, reviewed_at TEXT)")
        db.execute("INSERT OR IGNORE INTO approvals(id,payload) VALUES (?,?)",(key,payload))
    return key

def decide(path, key, decision, reviewer):
    if decision not in ("approved","rejected") or not isinstance(reviewer,str) or not reviewer.strip():
        raise ValueError("Invalid review")
    with closing(sqlite3.connect(path)) as db, db:
        cursor=db.execute("UPDATE approvals SET status=?,reviewer=?,reviewed_at=CURRENT_TIMESTAMP WHERE id=? AND status='pending'",(decision,reviewer,key))
        if cursor.rowcount!=1:
            raise ValueError("Unknown or already reviewed proposal")

def reviews(path):
    with closing(sqlite3.connect(path)) as db:
        db.row_factory=sqlite3.Row
        return [dict(row) for row in db.execute("SELECT * FROM approvals ORDER BY id")]
