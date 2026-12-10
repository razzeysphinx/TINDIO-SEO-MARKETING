"""Persistent per-workspace daily model request quota, reserved before calls."""
import sqlite3
from contextlib import closing
from datetime import datetime,timezone

class BudgetProvider:
    def __init__(self,path,provider,limit):
        if not 0<=limit<=1000:
            raise ValueError("Invalid daily call budget")
        self.path,self.provider,self.limit=path,provider,limit
    def generate(self,evidence):
        day=datetime.now(timezone.utc).date().isoformat()
        with closing(sqlite3.connect(self.path,timeout=10)) as db,db:
            db.execute("CREATE TABLE IF NOT EXISTS ai_usage(day TEXT PRIMARY KEY,calls INTEGER NOT NULL)")
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT OR IGNORE INTO ai_usage VALUES (?,0)",(day,))
            if db.execute("SELECT calls FROM ai_usage WHERE day=?",(day,)).fetchone()[0]>=self.limit:
                raise ValueError("Daily model request quota exhausted")
            db.execute("UPDATE ai_usage SET calls=calls+1 WHERE day=?",(day,))
        return self.provider.generate(evidence)
