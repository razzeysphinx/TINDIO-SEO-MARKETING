"""Local-first authenticated API. Each workspace has a separate database."""
import os
import secrets
import sqlite3
import json
import time
from pathlib import Path
from contextlib import closing
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPBasic
from .identity import authenticate
from .sessions import login,resolve,revoke
from .crawler import validate
from fastapi import Request
from pydantic import BaseModel, Field
from .business import validate_profile

app = FastAPI(title="TINDIO Marketing OS")
auth = HTTPBearer(auto_error=False)
basic = HTTPBasic(auto_error=False)

def workspace(request:Request, credentials=Depends(auth), individual=Depends(basic)):
    identity_db=os.getenv('MARKETING_IDENTITY_DB')
    if identity_db:
        permission='read' if request.method=='GET' else ('review' if request.url.path.startswith('/approvals/') else 'enqueue')
        session=resolve(identity_db,credentials.credentials,permission) if credentials else None
        name=session[1] if session else (authenticate(identity_db,individual.username,individual.password,permission) if individual and os.getenv('MARKETING_ALLOW_BASIC')=='1' else None)
        if not name:
            raise HTTPException(401,'Invalid credentials or permission')
        request.state.reviewer=session[0] if session else individual.username
        root=Path(os.environ.get('MARKETING_DATA_DIR','data'))
        root.mkdir(parents=True,exist_ok=True)
        if not name.isascii() or not name.replace('-','').isalnum():
            raise HTTPException(403,'Invalid workspace')
        return root/(name+'.sqlite3')
    if credentials is None:
        raise HTTPException(401,'Credentials required')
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
    db.execute('BEGIN IMMEDIATE')
    cols={r[1] for r in db.execute('PRAGMA table_info(jobs)')}
    for name,kind in [('attempts','INTEGER DEFAULT 0'),('lease','REAL'),('owner','TEXT')]:
        if name not in cols:
            db.execute('ALTER TABLE jobs ADD COLUMN '+name+' '+kind)
    db.commit()
    return db

class Job(BaseModel):
    run: int | None = Field(default=None,gt=0)
    seed: str | None = Field(default=None,max_length=2048)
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
        if (job.run is None)==(job.seed is None):
            raise ValueError('Choose exactly one run or seed')
        if job.seed:
            validate(job.seed)
            if job.seed not in json.loads(os.getenv('MARKETING_ALLOWED_SEEDS','[]')):
                raise ValueError('Seed not approved by operator')
    except ValueError as e:
        raise HTTPException(422,str(e))
    with closing(connect(path)) as db,db:
        db.execute('BEGIN IMMEDIATE')
        # Only existing workspace-local crawl runs may be referenced.
        try:
            ids={r[0] for r in db.execute("SELECT id FROM runs")}
        except sqlite3.OperationalError:
            ids=set()
        if not ({*job.competitors}|({job.run} if job.run else set()))<=ids:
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
def review(key:str,body:Review,request:Request,path=Depends(workspace)):
    from .approvals import decide
    try:
        decide(path,key,body.decision,getattr(request.state,"reviewer","workspace-token"))
    except (ValueError,sqlite3.OperationalError):
        raise HTTPException(409,"Invalid review")
    return {"recorded":True,"execution_enabled":False}

class Login(BaseModel):
    username: str = Field(max_length=128)
    password: str = Field(max_length=1024)

@app.post("/sessions")
def create_session(body:Login,request:Request):
    path=os.getenv("MARKETING_IDENTITY_DB")
    if not path:
        raise HTTPException(404,"Individual sessions disabled")
    token,status=login(path,body.username,body.password,request.client.host if request.client else "unknown")
    if not token:
        raise HTTPException(status,"Login rejected")
    return {"token":token,"expires_in":3600}

@app.delete("/sessions")
def end_session(credentials=Depends(auth)):
    path=os.getenv("MARKETING_IDENTITY_DB")
    if not path or not credentials:
        raise HTTPException(401,"Session required")
    revoke(path,credentials.credentials)
    return {"revoked":True}

@app.post("/jobs/{key}/cancel")
def cancel_job(key:int,path=Depends(workspace)):
    with closing(connect(path)) as db,db:
        changed=db.execute("UPDATE jobs SET status='cancelled',interval_seconds=NULL,owner=NULL,lease=NULL WHERE id=? AND status IN ('queued','running')",(key,))
        if not changed.rowcount:
            raise HTTPException(409,"Job cannot be cancelled")
        db.execute("INSERT INTO activity(job_id,event,created) VALUES (?,?,?)",(key,"cancelled",time.time()))
    return {"cancelled":True}
