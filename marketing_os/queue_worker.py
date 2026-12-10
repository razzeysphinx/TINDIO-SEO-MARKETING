"""Single-process polling worker; atomic claims, no publishing tools."""
import json
import os
import time
from pathlib import Path
from contextlib import closing
from .api import connect
from .storage import load_run, save_run
from .deadline import bounded_crawl as crawl
from .usage import BudgetProvider
from .agent_runtime import collaborate
from .providers import provider_from_env, DisabledProvider
from .memory import remember, recall
import uuid
from .integrated import integrated_run

def tick(path):
    with closing(connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        cols={r[1] for r in db.execute('PRAGMA table_info(jobs)')}
        for name,kind in [('attempts','INTEGER DEFAULT 0'),('lease','REAL'),('owner','TEXT')]:
            if name not in cols:
                db.execute('ALTER TABLE jobs ADD COLUMN '+name+' '+kind)
        now=time.time()
        db.execute("UPDATE jobs SET status='failed' WHERE status='running' AND (lease IS NULL OR lease<=?) AND attempts>=3",(now,))
        db.execute("UPDATE jobs SET status='queued' WHERE status='running' AND lease<=? AND attempts<3",(now,))
        row=db.execute("SELECT * FROM jobs WHERE status='queued' AND due<=? ORDER BY due,id LIMIT 1",(time.time(),)).fetchone()
        if row is None:
            db.commit()
            return False
        key=row["id"]
        owner=uuid.uuid4().hex
        db.execute("UPDATE jobs SET status='running',attempts=attempts+1,lease=?,owner=? WHERE id=?",(time.time()+3600,owner,key))
        db.execute("INSERT INTO activity(job_id,event,created) VALUES (?,?,?)",(key,"running",time.time()))
        db.commit()
        try:
            p=json.loads(row["payload"])
            if p.get("seed"):
                if p["seed"] not in json.loads(os.getenv("MARKETING_ALLOWED_SEEDS","[]")):
                    raise ValueError("Seed not approved")
                pages=crawl(p["seed"],max_pages=5)
                if not pages:
                    raise ValueError("Empty crawl")
                save_run(path,p["seed"],pages)
            else:
                pages=load_run(path,p["run"])
            result=integrated_run(pages,{str(i):load_run(path,i) for i in p["competitors"]},p["profile"],p["queries"],approval_db=path)
            provider=provider_from_env()
            if not isinstance(provider,DisabledProvider):
                try:
                    prior=recall(path,"collaboration",limit=1)
                except __import__("sqlite3").OperationalError:
                    prior=[]
                provider=BudgetProvider(path,provider,int(os.getenv("MARKETING_DAILY_AI_CALLS","20")))
                result["agent_drafts"]=collaborate({"recommendations":result["recommendations"][:10],"prior_unverified":prior},provider,max_calls=3)
                remember(path,"collaboration",str(key),result["agent_drafts"])
            status="completed"
        except Exception as exc:
            result={"error":type(exc).__name__}
            status="queued" if row["attempts"]<2 else "failed"
        with db:
            changed=db.execute("UPDATE jobs SET status=?,result=?,due=?,lease=NULL,owner=NULL WHERE id=? AND owner=?",(status,json.dumps(result),time.time()+60,key,owner))
            if not changed.rowcount:
                return True
            db.execute("INSERT INTO activity(job_id,event,created) VALUES (?,?,?)",(key,status,time.time()))
            if row["interval_seconds"] and status=="completed":
                now=time.time()
                db.execute("INSERT INTO jobs(payload,created,due,interval_seconds) VALUES (?,?,?,?)",(row["payload"],now,now+row["interval_seconds"],row["interval_seconds"]))
        return True

def main():
    root=Path(os.environ.get("MARKETING_DATA_DIR","data"))
    while True:
        for name in json.loads(os.getenv("MARKETING_WORKSPACE_TOKENS","{}")):
            if name.isascii() and name.replace("-","").isalnum():
                path=root/(name+".sqlite3")
                if path.exists():
                    tick(path)
        time.sleep(2)

if __name__=="__main__":
    main()
