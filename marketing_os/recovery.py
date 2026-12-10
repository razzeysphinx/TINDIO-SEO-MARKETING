"""Lease-based queue primitives for a future worker migration."""
import sqlite3
import time
from contextlib import closing

def initialize(path):
    with closing(sqlite3.connect(path)) as db,db:
        db.execute("CREATE TABLE IF NOT EXISTS durable_jobs(id INTEGER PRIMARY KEY,payload TEXT,status TEXT DEFAULT 'queued',attempts INTEGER DEFAULT 0,due REAL,lease REAL,owner TEXT)")

def claim(path,owner,now=None,lease_seconds=300,max_attempts=3):
    now=time.time() if now is None else now
    with closing(sqlite3.connect(path)) as db,db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("UPDATE durable_jobs SET status='failed' WHERE status='running' AND lease<=? AND attempts>=?",(now,max_attempts))
        row=db.execute("SELECT id,payload FROM durable_jobs WHERE attempts<? AND ((status='queued' AND due<=?) OR (status='running' AND lease<=?)) ORDER BY id LIMIT 1",(max_attempts,now,now)).fetchone()
        if row:
            db.execute("UPDATE durable_jobs SET status='running',attempts=attempts+1,lease=?,owner=? WHERE id=?",(now+lease_seconds,owner,row[0]))
        return row

def finish(path,key,owner,success,now=None,max_attempts=3):
    now=time.time() if now is None else now
    with closing(sqlite3.connect(path)) as db,db:
        result=db.execute("UPDATE durable_jobs SET status=CASE WHEN ? THEN 'completed' WHEN attempts>=? THEN 'failed' ELSE 'queued' END,due=?,owner=NULL,lease=NULL WHERE id=? AND owner=? AND status='running' AND lease>?",(success,max_attempts,now+60,key,owner,now))
        return result.rowcount==1
