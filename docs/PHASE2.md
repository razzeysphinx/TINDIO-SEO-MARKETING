# Phase 2 usage

Run `python -m marketing_os.phase2 https://your-site.example --competitor https://competitor.example --pages 10 --db marketing.sqlite3` only for sites whose policies permit crawling. Run `python -m unittest discover -s tests`.

The crawler pins validated public IPs, verifies TLS, rejects redirects and nonstandard ports, respects robots rules, limits response size and stays on the seed origin. It uses static HTML and UTF-8 decoding. No JS rendering, search ranking measurements, authentication, or AI calls. Socket timeout is not a total job deadline; deploy only after independent security review and add network-level egress controls. SQLite stores extracted evidence, not raw HTML. Keep database files outside version control. Benchmark percentages describe sampled pages, not search performance.
