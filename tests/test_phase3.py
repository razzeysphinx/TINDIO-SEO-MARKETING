import unittest
from unittest.mock import patch
from marketing_os.extract import extract
from marketing_os.orchestrator import run
from marketing_os.workers import default_workers, Recommendation, QAWorker
from marketing_os.providers import provider_from_env, DisabledProvider

class Phase3Tests(unittest.TestCase):
    def test_workers(self):
        self.assertEqual(len(default_workers()),9)
        page = extract("https://example.com/","<p>POS</p>")
        report = run([page],{},{"goals":["demo bookings"]})
        self.assertEqual(report["worker_errors"],[])
        self.assertTrue(all(r["approval_required"] for r in report["recommendations"]))
        self.assertIn("seo",{r["worker"] for r in report["recommendations"]})
        self.assertIsNone(report["ai_summary"])
    def test_qa(self):
        self.assertEqual(QAWorker().validate([Recommendation("seo","unknown","x","y")],{"known"}),[])
    def test_provider_failure(self):
        class Broken:
            def generate(self,evidence):
                raise RuntimeError("secret")
        report = run([],{}, {},Broken())
        self.assertEqual(report["worker_errors"],[{"worker":"provider","error":"RuntimeError"}])
    def test_default_provider(self):
        with patch.dict("os.environ",{"MARKETING_AI_PROVIDER":"disabled"}):
            self.assertIsInstance(provider_from_env(),DisabledProvider)
    def test_competitor(self):
        a=extract("https://a.example/","<p>Empty</p>")
        b=extract("https://b.example/","<title>Title</title>")
        report=run([a],{"b":[b]}, {})
        self.assertIn("competitor",{r["worker"] for r in report["recommendations"]})
