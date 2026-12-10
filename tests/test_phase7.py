import tempfile
import unittest
import sqlite3
from pathlib import Path
from marketing_os.identity import provision,authenticate
from marketing_os.agent_runtime import collaborate
from marketing_os.memory import remember,recall
from marketing_os.recovery import initialize,claim,finish

class Phase7Tests(unittest.TestCase):
    def test_roles(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"users.db"
            provision(p,"alice","long-password-1234","alpha","viewer")
            self.assertEqual(authenticate(p,"alice","long-password-1234","read"),"alpha")
            self.assertIsNone(authenticate(p,"alice","long-password-1234","review"))
            self.assertIsNone(authenticate(p,"alice","wrong","read"))
    def test_agents(self):
        class Mock:
            def generate(self,payload):
                return payload["role"]
        r=collaborate({"source":"fixture"},Mock(),max_calls=2)
        self.assertEqual(r["calls"],2)
        self.assertFalse(r["execution_enabled"])
        self.assertTrue(all(not d["verified"] for d in r["drafts"]))
    def test_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"memory.db"
            remember(p,"seo","fixture",{"draft":"test"})
            self.assertEqual(recall(p,"seo"),[{"draft":"test"}])
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"queue.db"
            initialize(p)
            with sqlite3.connect(p) as db:
                db.execute("INSERT INTO durable_jobs(payload,due) VALUES ('{}',0)")
            self.assertEqual(claim(p,"first",now=1,lease_seconds=2)[0],1)
            self.assertIsNone(claim(p,"second",now=2))
            self.assertEqual(claim(p,"second",now=4)[0],1)
            self.assertFalse(finish(p,1,"first",True,now=4))
            self.assertTrue(finish(p,1,"second",True,now=4))
