"""Local-first authenticated API. Each workspace has a separate database."""
import os
import secrets
import sqlite3
import json
import time
from pathlib import Path
from contextlib import closing
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field
from .business import validate_profile

app = FastAPI(title="TINDIO Marketing OS")
auth = HTTPBearer()

def workspace(credentials=Depends(auth)):
    # Provision tokens out of band; one token maps to exactly one workspace.
    mapping=json.loads(os.environ.get("MARKETING_WORKSPACE_TOKENS","{}"))
    for name, token in mapping.items():
        if isinstance(token,str) and len(token)>=32 and secrets.compare_digest(token,credentials.credentials):
            if not name.isascii() or not name.replace("-","").isalnum():
                break
            root=Path(os.environ.get("MARKETING_DATA_DIR","data"))
            root.mkdir(parents=True,exist_ok=True)
            return root/(name+".sqlite3")
    raise HTTPException(401,"Invalid credentials")

def connect(path):
    db=sqlite3.connect(path,timeout=10)
    db.row_factory=sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, payload TEXT, status TEXT DEFAULT 'queued', result TEXT, created REAL, due REAL, interval_seconds INTEGER);
    CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY, job_id INTEGER, event TEXT, created REAL);
    """)
    return db

class Job(BaseModel):
    run: int = Field(gt=0)
    competitors: list[int] = Field(default_factory=list,max_length=5)
    profile: dict
    queries: list[str] = Field(default_factory=list,max_length=20)
    delay_seconds: int = Field(default=0,ge=0,le=604800)
    interval_seconds: int | None = Field(default=None,ge=3600,le=2592000)

@app.get("/health")
def health():
    return {"status":"ok"}

@app.get("/jobs")
def jobs(path=Depends(workspace)):
    with closing(connect(path)) as db:
        return [dict(r) for r in db.execute("SELECT * FROM jobs ORDER BY id DESC LIMIT 100")]

@app.post("/jobs",status_code=201)
def enqueue(job:Job,path=Depends(workspace)):
    try:
        validate_profile(job.profile)
    except ValueError as e:
        raise HTTPException(422,str(e))
    with closing(connect(path)) as db,db:
        # Only existing workspace-local crawl runs may be referenced.
        try:
            ids={r[0] for r in db.execute("SELECT id FROM runs")}
        except sqlite3.OperationalError:
            ids=set()
        if not {job.run,*job.competitors}<=ids:
            raise HTTPException(404,"Crawl run not found in workspace")
        now=time.time()
        if db.execute("SELECT count(*) FROM jobs WHERE status IN ('queued','running')").fetchone()[0]>=100:
            raise HTTPException(429,"Queue full")
        key=db.execute("INSERT INTO jobs(payload,created,due,interval_seconds) VALUES (?,?,?,?)",(job.model_dump_json(),now,now+job.delay_seconds,job.interval_seconds)).lastrowid
        db.execute("INSERT INTO activity(job_id,event,created) VALUES (?,?,?)",(key,"queued",now))
        return {"id":key}

@app.get("/activity")
def activity(path=Depends(workspace)):
    with closing(connect(path)) as db:
        return [dict(r) for r in db.execute("SELECT * FROM activity ORDER BY id DESC LIMIT 100")]

@app.get("/approvals")
def approvals(path=Depends(workspace)):
    from .approvals import reviews
    try:
        return reviews(path)
    except sqlite3.OperationalError:
        return []

class Review(BaseModel):
    decision: str

@app.post("/approvals/{key}")
def review(key:str,body:Review,path=Depends(workspace)):
    from .approvals import decide
    try:
        decide(path,key,body.decision,"workspace-token")
    except (ValueError,sqlite3.OperationalError):
        raise HTTPException(409,"Invalid review")
    return {"recorded":True,"execution_enabled":False}
