import unittest
import tempfile
from pathlib import Path
from marketing_os.business import validate_profile
from marketing_os.professional import plan_workers,validate_plans,SPECS
from marketing_os.integrated import integrated_run
from marketing_os.approvals import register,decide,reviews
from marketing_os.search_providers import MockSearch
from marketing_os.extract import extract

class Phase5Tests(unittest.TestCase):
    def test_all_workers(self):
        evidence={key:{"value":"fixture"} for key,_ in SPECS.values()}
        plans,missing=plan_workers(evidence)
        self.assertEqual(len(plans),12)
        self.assertEqual(missing,[])
        self.assertEqual(validate_plans(plans,evidence),plans)
    def test_missing(self):
        plans,missing=plan_workers({})
        self.assertEqual(plans,[])
        self.assertEqual(len(missing),12)
    def test_invalid_evidence(self):
        plans,_=plan_workers({"goals":{}})
        plans[0]["evidence_id"]="fake"
        self.assertNotIn(plans[0],validate_plans(plans,{"goals":{}}))
    def test_safety(self):
        for p in [{"automatic_publishing":True},{"automatic_spending":True},{"budget":{"amount":-1,"currency":"PHP"}}]:
            with self.assertRaises(ValueError):
                validate_profile(p)
    def test_integrated(self):
        page=extract("https://example.com","<title>POS</title>")
        report=integrated_run([page],{},{"goals":["demo"]},["pos"],MockSearch({}))
        self.assertFalse(report["execution_enabled"])
        self.assertIsNone(report["search_intelligence"]["keywords"][0]["impressions"])
        self.assertNotIn("metrics",report["evidence"])
        self.assertTrue(report["recommendations"])
    def test_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"review.db"
            proposal={"approval_required":True,"proposal":"test"}
            key=register(path,proposal)
            self.assertEqual(register(path,proposal),key)
            decide(path,key,"approved","local reviewer")
            self.assertEqual(reviews(path)[0]["status"],"approved")
            with self.assertRaises(ValueError):
                decide(path,key,"rejected","local reviewer")
