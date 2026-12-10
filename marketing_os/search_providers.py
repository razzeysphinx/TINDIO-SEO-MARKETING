"""Explicit provider configuration; no fabricated volume or ranking data."""
import json
import os
import urllib.request
from urllib.parse import quote
from typing import Protocol

class SearchProvider(Protocol):
    def search(self, query): ...

def request_json(url, headers, payload=None):
    request = urllib.request.Request(url, headers=headers, data=None if payload is None else json.dumps(payload).encode())
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read(2_000_001)
        if len(data)>2_000_000:
            raise ValueError("Response too large")
        return json.loads(data)

class BraveSearch:
    def __init__(self, key):
        if not key:
            raise ValueError("BRAVE_SEARCH_API_KEY required")
        self.key = key
    def search(self, query):
        data = request_json("https://api.search.brave.com/res/v1/web/search?count=10&q="+quote(query,safe=""),
                            {"Accept":"application/json","X-Subscription-Token":self.key})
        return [{"url":r["url"],"title":r.get("title",""),"snippet":r.get("description",""),"position":i}
                for i,r in enumerate(data.get("web",{}).get("results",[]),1)]

class MockSearch:
    def __init__(self, fixtures):
        self.fixtures = fixtures
    def search(self, query):
        return self.fixtures.get(query, [])

class SearchConsole:
    def __init__(self, token):
        if not token:
            raise ValueError("Google OAuth access token required")
        self.token = token
    def query(self, site, start, end, limit=1000, offset=0):
        if not 1 <= limit <= 25000 or offset < 0:
            raise ValueError("Invalid pagination")
        return request_json("https://www.googleapis.com/webmasters/v3/sites/"+quote(site,safe="")+"/searchAnalytics/query",
            {"Authorization":"Bearer "+self.token,"Content-Type":"application/json"},
            {"startDate":start,"endDate":end,"dimensions":["query"],"rowLimit":limit,"startRow":offset}).get("rows",[])

def search_from_env():
    name = os.getenv("MARKETING_SEARCH_PROVIDER","disabled")
    if name == "disabled":
        return None
    if name == "brave":
        return BraveSearch(os.getenv("BRAVE_SEARCH_API_KEY"))
    raise ValueError("Unknown search provider")
