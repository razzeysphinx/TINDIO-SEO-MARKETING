import argparse
import json
from .crawler import crawl
from .storage import save_run
from .benchmark import compare

def main():
    p = argparse.ArgumentParser()
    p.add_argument("website")
    p.add_argument("--competitor", action="append", default=[])
    p.add_argument("--pages", type=int, default=10)
    p.add_argument("--db", default="marketing.sqlite3")
    a = p.parse_args()
    if len(a.competitor) > 5:
        p.error("At most five competitors per run")
    own = crawl(a.website, a.pages)
    save_run(a.db, a.website, own)
    rivals = {}
    for url in a.competitor:
        rivals[url] = crawl(url, a.pages)
        save_run(a.db, url, rivals[url])
    print(json.dumps(compare(own, rivals), indent=2))

if __name__ == "__main__":
    main()
