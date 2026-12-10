import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from marketing_os.api import app
from marketing_os.identity import provision
from marketing_os.queue_worker import tick
from marketing_os.extract import extract

class IntegrationTests(unittest.TestCase):
    def test_individual_and_fresh_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            identity=Path(tmp)/"identity.db"
            provision(identity,"analyst","long-password-1234","alpha","analyst")
            provision(identity,"viewer","long-password-1234","alpha","viewer")
            seed="https://example.com/"
            with patch.dict(os.environ,{"MARKETING_DATA_DIR":tmp,"MARKETING_IDENTITY_DB":str(identity),"MARKETING_ALLOWED_SEEDS":'["https://example.com/"]',"MARKETING_AI_PROVIDER":"disabled","MARKETING_ALLOW_BASIC":"1"}):
                c=TestClient(app)
                a=("analyst","long-password-1234")
                v=("viewer","long-password-1234")
                payload={"seed":seed,"profile":{"goals":["demo"]}}
                self.assertEqual(c.post("/jobs",auth=v,json=payload).status_code,401)
                self.assertEqual(c.post("/jobs",auth=a,json={**payload,"seed":"http://localhost"}).status_code,422)
                self.assertEqual(c.post("/jobs",auth=a,json=payload).status_code,201)
                with patch("marketing_os.queue_worker.crawl",return_value=[extract(seed,"<title>POS</title>")]):
                    self.assertTrue(tick(Path(tmp)/"alpha.sqlite3"))
                self.assertEqual(c.get("/jobs",auth=v).json()[0]["status"],"completed")
