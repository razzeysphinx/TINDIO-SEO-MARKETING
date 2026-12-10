"""Bounded, same-origin, public-network-only HTML crawler."""
import http.client
import ipaddress
import socket
import ssl
import time
from collections import deque
from urllib.parse import urlsplit, urljoin, urldefrag
from urllib.robotparser import RobotFileParser
from .extract import extract

AGENT = "TindioMarketingBot"

def validate(url):
    p = urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname or p.username is not None or p.password is not None:
        raise ValueError("Invalid URL")
    port = p.port or (443 if p.scheme == "https" else 80)
    if port != (443 if p.scheme == "https" else 80):
        raise ValueError("Nonstandard port")
    if any(ord(c) < 33 or ord(c) == 127 for c in url) or "\\" in url:
        raise ValueError("Invalid characters")
    return p, port

def public_addresses(host, port):
    addresses = list(dict.fromkeys(x[4][0] for x in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)))
    if not addresses or any(not ipaddress.ip_address(a).is_global or ipaddress.ip_address(a).is_multicast for a in addresses):
        raise ValueError("Nonpublic address")
    return addresses

def fetch(url, limit=2_000_000, timeout=10):
    p, port = validate(url)
    ip = public_addresses(p.hostname, port)[0]
    # Pin the validated address; TLS still verifies the original hostname.
    conn = (http.client.HTTPSConnection(p.hostname, port, timeout=timeout, context=ssl.create_default_context())
            if p.scheme == "https" else http.client.HTTPConnection(p.hostname, port, timeout=timeout))
    conn._create_connection = lambda address, timeout=None, source_address=None: socket.create_connection((ip, port), timeout, source_address)
    try:
        conn.request("GET", (p.path or "/") + ("?" + p.query if p.query else ""), headers={"User-Agent": AGENT, "Accept-Encoding": "identity"})
        response = conn.getresponse()
        # Redirects deliberately not followed.
        if response.status != 200:
            return response.status, "", ""
        if response.getheader("Content-Encoding", "identity").lower() != "identity":
            raise ValueError("Unsupported encoding")
        body = response.read(limit + 1)
        if len(body) > limit:
            raise ValueError("Response too large")
        return response.status, response.getheader("Content-Type", ""), body.decode("utf-8", errors="replace")
    finally:
        conn.close()

def origin(url):
    p, port = validate(url)
    return p.scheme, p.hostname, port

def crawl(seed, max_pages=10, delay=1.0, transport=fetch):
    if not 1 <= max_pages <= 100 or not 1 <= delay <= 60:
        raise ValueError("Invalid crawl budget")
    base = origin(seed)
    robots_url = urljoin(seed, "/robots.txt")
    status, _, body = transport(robots_url)
    if status not in (200, 404, 410):
        raise ValueError("Robots policy unavailable; crawl denied")
    robots = RobotFileParser()
    robots.parse(body.splitlines() if status == 200 else [])
    delay = max(delay, robots.crawl_delay(AGENT) or 0)
    if delay > 60:
        raise ValueError("Robots delay exceeds job limit")
    queue = deque([urldefrag(seed)[0]])
    seen = set()
    pages = []
    while queue and len(seen) < max_pages:
        url = queue.popleft()
        if url in seen or not robots.can_fetch(AGENT, url):
            continue
        seen.add(url)
        time.sleep(delay)
        status, kind, html = transport(url)
        if status != 200 or kind.split(";")[0].strip().lower() not in ("text/html", "application/xhtml+xml"):
            continue
        page = extract(url, html)
        pages.append(page)
        for link in page["links"]:
            try:
                if origin(link) == base and link not in seen and len(queue) < max_pages * 10:
                    queue.append(link)
            except ValueError:
                continue
    return pages
