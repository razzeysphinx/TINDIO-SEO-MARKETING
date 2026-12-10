import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from marketing_os.api import app
from marketing_os.storage import save_run
from marketing_os.extract import extract
from marketing_os.queue_worker import tick
from pathlib import Path

class Phase6Tests(unittest.TestCase):
    def test_isolation_and_queue(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"MARKETING_DATA_DIR":tmp,"MARKETING_WORKSPACE_TOKENS":'{"alpha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","beta":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}'}):
            c=TestClient(app)
            a={"Authorization":"Bearer "+"a"*32}
            b={"Authorization":"Bearer "+"b"*32}
            self.assertEqual(c.get("/jobs").status_code,401)
            path=Path(tmp)/"alpha.sqlite3"
            run=save_run(path,"https://example.com",[extract("https://example.com","<title>POS</title>")])
            payload={"run":run,"profile":{"goals":["demo"]}}
            self.assertEqual(c.post("/jobs",headers=b,json=payload).status_code,404)
            self.assertEqual(c.post("/jobs",headers=a,json=payload).status_code,201)
            self.assertTrue(tick(path))
            self.assertEqual(c.get("/jobs",headers=a).json()[0]["status"],"completed")
            self.assertEqual(c.get("/jobs",headers=b).json(),[])
            self.assertTrue(c.get("/approvals",headers=a).json())
            self.assertEqual(c.get("/approvals",headers=b).json(),[])
