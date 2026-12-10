import unittest
from unittest.mock import patch
from marketing_os.search_providers import MockSearch, SearchConsole, BraveSearch
from marketing_os.search_intelligence import research, intent, cluster, changes, visibility, content_gaps, prioritize
from marketing_os.extract import extract

class Phase4Tests(unittest.TestCase):
    def test_missing_metrics(self):
        rows=research(["best pos"],MockSearch({"best pos":[{"url":"https://example.com"}]}))
        self.assertIsNone(rows[0]["search_volume"])
        self.assertIsNone(rows[0]["impressions"])
        self.assertEqual(rows[0]["intent"],"commercial")
    def test_console(self):
        with patch("marketing_os.search_providers.request_json",return_value={"rows":[{"keys":["pos"],"impressions":12}]}) as req:
            rows=SearchConsole("mock").query("sc-domain:example.com","2026-01-01","2026-01-31")
            self.assertIn("sc-domain%3Aexample.com",req.call_args.args[0])
            self.assertEqual(research([],console_rows=rows)[0]["impressions"],12)
    def test_brave(self):
        with patch("marketing_os.search_providers.request_json",return_value={"web":{"results":[{"url":"https://example.com"}]}}):
            self.assertEqual(BraveSearch("mock").search("pos")[0]["position"],1)
    def test_cluster(self):
        self.assertEqual(cluster(["pos software","software pos"]),[["pos software","software pos"]])
        self.assertEqual(intent("pos"),"unknown")
    def test_changes_gaps(self):
        a=extract("https://example.com","<title>POS</title>")
        b=extract("https://example.com","<title>Inventory POS</title>")
        self.assertEqual(changes([a],[b])["changed"],[a["url"]])
        self.assertEqual(content_gaps([a],{"rival":[b]})["rival"],["inventory"])
    def test_visibility(self):
        self.assertIsNone(visibility("example.com",[])["citation_rate"])
        self.assertEqual(visibility("example.com",[{"citations":["https://evil-example.com"]},{"citations":["https://www.example.com"]},{}])["citation_rate"],0.5)
    def test_priority(self):
        rows=research(["unknown"],console_rows=[{"keys":["observed"],"impressions":5}])
        self.assertEqual(prioritize(rows)[0]["query"],"observed")
