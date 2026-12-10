import unittest
from marketing_os.audit import audit

class AuditTests(unittest.TestCase):
    def test_missing(self):
        self.assertEqual(len(audit("<p>Hello</p>")["findings"]), 4)
    def test_complete(self):
        self.assertEqual(audit('<title>POS</title><meta name="description" content="POS software"><h1>POS</h1><h2>Features</h2>')["findings"], [])
