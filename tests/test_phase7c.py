import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from marketing_os.api import app
from marketing_os.identity import provision
from marketing_os.usage import BudgetProvider

class HardeningTests(unittest.TestCase):
    def test_session_and_cancel(self):
        with tempfile.TemporaryDirectory() as tmp:
            identity=Path(tmp)/"identity.db"
            provision(identity,"alice","long-password-1234","alpha","analyst")
            with patch.dict(os.environ,{"MARKETING_DATA_DIR":tmp,"MARKETING_IDENTITY_DB":str(identity),"MARKETING_ALLOWED_SEEDS":'["https://example.com/"]'}):
                c=TestClient(app)
                r=c.post("/sessions",json={"username":"alice","password":"long-password-1234"})
                self.assertEqual(r.status_code,200)
                h={"Authorization":"Bearer "+r.json()["token"]}
                job=c.post("/jobs",headers=h,json={"seed":"https://example.com/","profile":{"goals":["demo"]}})
                self.assertEqual(job.status_code,201)
                self.assertEqual(c.post("/jobs/"+str(job.json()["id"])+"/cancel",headers=h).status_code,200)
                self.assertEqual(c.get("/jobs",headers=h).json()[0]["status"],"cancelled")
                self.assertEqual(c.delete("/sessions",headers=h).status_code,200)
                self.assertEqual(c.get("/jobs",headers=h).status_code,401)
    def test_budget(self):
        class Mock:
            def generate(self,evidence):
                return "draft"
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"usage.db"
            self.assertEqual(BudgetProvider(p,Mock(),1).generate({}),"draft")
            with self.assertRaises(ValueError):
                BudgetProvider(p,Mock(),1).generate({})
