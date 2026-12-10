import hashlib
import json
from html.parser import HTMLParser
from urllib.parse import urljoin, urldefrag
from .audit import audit

class Extractor(HTMLParser):
    def __init__(self, url):
        super().__init__()
        self.url = url
        self.links = set()
        self.canonical = None
        self.schemas = []
        self.script = None
        self.description = ""
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.add(urldefrag(urljoin(self.url, a["href"]))[0])
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split() and a.get("href"):
            self.canonical = urljoin(self.url, a["href"])
        if tag == "meta" and (a.get("name") or "").lower() == "description":
            self.description = a.get("content") or ""
        if tag == "script" and a.get("type") == "application/ld+json":
            self.script = []
    def handle_data(self, data):
        if self.script is not None:
            self.script.append(data)
    def handle_endtag(self, tag):
        if tag == "script" and self.script is not None:
            try:
                self.schemas.append(json.loads("".join(self.script)))
            except (ValueError, RecursionError):
                pass
            self.script = None

def extract(url, html):
    parser = Extractor(url)
    parser.feed(html)
    parser.close()
    return {"url": url, "sha256": hashlib.sha256(html.encode()).hexdigest(),
            "links": sorted(parser.links), "canonical": parser.canonical,
            "description": parser.description, "structured_data": parser.schemas,
            "audit": audit(html)}
