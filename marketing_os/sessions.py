"""Revocable opaque sessions; only token digests are stored."""
import hashlib
import secrets
import sqlite3
import time
from contextlib import closing
from .identity import authenticate, ROLES

def setup(db):
    db.execute("CREATE TABLE IF NOT EXISTS sessions(digest TEXT PRIMARY KEY, username TEXT NOT NULL, expires REAL NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS login_limits(bucket TEXT PRIMARY KEY, count INTEGER, expires REAL)")

def login(path,username,password,bucket):
    with closing(sqlite3.connect(path,timeout=10)) as db,db:
        setup(db)
        db.execute("BEGIN IMMEDIATE")
        now=time.time()
        db.execute("DELETE FROM login_limits WHERE expires<=?",(now,))
        db.execute("DELETE FROM sessions WHERE expires<=?",(now,))
        key=hashlib.sha256(bucket.encode()).hexdigest()
        db.execute("INSERT INTO login_limits VALUES (?,1,?) ON CONFLICT(bucket) DO UPDATE SET count=count+1",(key,now+60))
        if db.execute("SELECT count FROM login_limits WHERE bucket=?",(key,)).fetchone()[0]>10:
            return None,429
    if not authenticate(path,username,password,"read"):
        return None,401
    token=secrets.token_urlsafe(48)
    with closing(sqlite3.connect(path)) as db,db:
        db.execute("INSERT INTO sessions VALUES (?,?,?)",(hashlib.sha256(token.encode()).hexdigest(),username,time.time()+3600))
    return token,200

def resolve(path,token,permission):
    with closing(sqlite3.connect(path)) as db,db:
        setup(db)
        row=db.execute("SELECT u.username,u.workspace,u.role FROM sessions s JOIN users u ON s.username=u.username WHERE s.digest=? AND s.expires>?",(hashlib.sha256(token.encode()).hexdigest(),time.time())).fetchone()
    return row[:2] if row and permission in ROLES.get(row[2],set()) else None

def revoke(path,token):
    with closing(sqlite3.connect(path)) as db,db:
        setup(db)
        db.execute("DELETE FROM sessions WHERE digest=?",(hashlib.sha256(token.encode()).hexdigest(),))
