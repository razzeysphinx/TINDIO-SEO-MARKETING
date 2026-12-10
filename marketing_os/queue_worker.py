"""Single-process polling worker; atomic claims, no publishing tools."""
import json
import os
import time
from pathlib import Path
from contextlib import closing
from .api import connect
from .storage import load_run
from .integrated import integrated_run

def tick(path):
    with closing(connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT * FROM jobs WHERE status='queued' AND due<=? ORDER BY due,id LIMIT 1",(time.time(),)).fetchone()
        if row is None:
            db.commit()
            return False
        key=row["id"]
        db.execute("UPDATE jobs SET status='running' WHERE id=?",(key,))
        db.execute("INSERT INTO activity(job_id,event,created) VALUES (?,?,?)",(key,"running",time.time()))
        db.commit()
        try:
            p=json.loads(row["payload"])
            result=integrated_run(load_run(path,p["run"]),{str(i):load_run(path,i) for i in p["competitors"]},p["profile"],p["queries"],approval_db=path)
            status="completed"
        except Exception as exc:
            result={"error":type(exc).__name__}
            status="failed"
        with db:
            db.execute("UPDATE jobs SET status=?,result=? WHERE id=?",(status,json.dumps(result),key))
            db.execute("INSERT INTO activity(job_id,event,created) VALUES (?,?,?)",(key,status,time.time()))
            if row["interval_seconds"] and status=="completed":
                now=time.time()
                db.execute("INSERT INTO jobs(payload,created,due,interval_seconds) VALUES (?,?,?,?)",(row["payload"],now,now+row["interval_seconds"],row["interval_seconds"]))
        return True

def main():
    root=Path(os.environ.get("MARKETING_DATA_DIR","data"))
    while True:
        for path in sorted(root.glob("*.sqlite3")):
            tick(path)
        time.sleep(2)

if __name__=="__main__":
    main()
