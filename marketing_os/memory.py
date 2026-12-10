import sqlite3
import json
from contextlib import closing

def remember(path,role,evidence_id,draft):
    with closing(sqlite3.connect(path)) as db,db:
        db.execute("CREATE TABLE IF NOT EXISTS agent_memory(id INTEGER PRIMARY KEY,role TEXT,evidence_id TEXT,draft TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP)")
        db.execute("INSERT INTO agent_memory(role,evidence_id,draft) VALUES (?,?,?)",(role,evidence_id,json.dumps(draft)))

def recall(path,role,limit=10):
    if not 1<=limit<=100:
        raise ValueError("Invalid limit")
    with closing(sqlite3.connect(path)) as db:
        return [json.loads(r[0]) for r in db.execute("SELECT draft FROM agent_memory WHERE role=? ORDER BY id DESC LIMIT ?",(role,limit))]
