import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from marketing_os.crawler import validate, public_addresses, crawl
from marketing_os.extract import extract
from marketing_os.storage import save_run, load_run
from marketing_os.benchmark import compare

class Phase2Tests(unittest.TestCase):
    def test_bad_urls(self):
        for url in ["file:///etc/passwd", "http://user@host/", "https://host:444/"]:
            with self.assertRaises(ValueError):
                validate(url)
    def test_private_dns(self):
        with patch("socket.getaddrinfo", return_value=[(2,1,6,"",("127.0.0.1",80))]):
            with self.assertRaises(ValueError):
                public_addresses("example.com",80)
    def test_robots(self):
        with patch("marketing_os.crawler.time.sleep"):
            self.assertEqual(crawl("https://example.com/private", transport=lambda u:(200,"text/plain","User-agent: *\nDisallow: /private")), [])
    def test_extraction_storage_benchmark(self):
        page = extract("https://example.com/", '<title>POS</title><a href="/demo#x">Demo</a><script type="application/ld+json">{"@type":"Product"}</script>')
        self.assertEqual(page["links"], ["https://example.com/demo"])
        self.assertEqual(page["structured_data"][0]["@type"], "Product")
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp)/"test.db"
            self.assertEqual(load_run(db,save_run(db,page["url"],[page])),[page])
        self.assertEqual(compare([page],{"empty":[]})["competitors"]["empty"]["metrics"]["title_coverage"],None)
    def test_crawl_scope(self):
        calls = []
        def transport(url):
            calls.append(url)
            if url.endswith("robots.txt"):
                return 404,"",""
            return 200,"text/html",'<a href="https://other.example/">Other</a><a href="/next">Next</a>'
        with patch("marketing_os.crawler.time.sleep"):
            self.assertEqual(len(crawl("https://example.com/",2,transport=transport)),2)
        self.assertNotIn("https://other.example/",calls)
