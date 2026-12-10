from html.parser import HTMLParser
from collections import Counter

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = Counter()
        self.meta = {}
        self.title = ""
        self.in_title = False
    def handle_starttag(self, tag, attrs):
        self.tags[tag] += 1
        a = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            self.meta[(a.get("name") or "").lower()] = a.get("content") or ""
    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
    def handle_data(self, data):
        if self.in_title:
            self.title += data

def audit(html):
    page = Page()
    page.feed(html)
    findings = []
    def check(condition, module, evidence, action):
        if not condition:
            findings.append(dict(module=module, evidence=evidence, recommendation=action, approval_required=True))
    check(page.title.strip(), "SEO", "Missing or empty title", "Write a descriptive page title.")
    check(page.meta.get("description", "").strip(), "SEO", "Missing meta description", "Write an accurate page summary.")
    check(page.tags["h1"] == 1, "SEO", f"H1 count: {page.tags['h1']}", "Review primary heading structure.")
    check(page.tags["h2"] > 0, "AEO", "No H2 headings", "Consider descriptive sections answering relevant customer questions.")
    return {"title": page.title.strip(), "headings": {k: page.tags[k] for k in ("h1","h2","h3")}, "findings": findings, "limitations": ["Static HTML only", "GEO visibility and rankings not measured"]}
