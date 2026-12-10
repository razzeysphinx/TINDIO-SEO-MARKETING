import argparse
import json
import os
from pathlib import Path
from .storage import load_run
from .search_providers import SearchConsole, search_from_env
from .search_intelligence import research, cluster, coverage, content_gaps, changes, visibility, prioritize

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",required=True)
    p.add_argument("--run",type=int,required=True)
    p.add_argument("--previous-run",type=int)
    p.add_argument("--competitor-run",type=int,action="append",default=[])
    p.add_argument("--query",action="append",default=[])
    p.add_argument("--gsc-site")
    p.add_argument("--start")
    p.add_argument("--end")
    p.add_argument("--citation-samples",type=Path)
    p.add_argument("--domain")
    a=p.parse_args()
    own=load_run(a.db,a.run)
    rivals={str(i):load_run(a.db,i) for i in a.competitor_run}
    rows=[]
    if a.gsc_site:
        if not a.start or not a.end:
            p.error("GSC requires start and end dates")
        rows=SearchConsole(os.getenv("GOOGLE_ACCESS_TOKEN")).query(a.gsc_site,a.start,a.end)
    if a.citation_samples and not a.domain:
        p.error("Citation samples require domain")
    keywords=research(a.query,search_from_env(),rows)
    report={"keywords":keywords,"clusters":cluster([r["query"] for r in keywords]),
            "topical_coverage":coverage(own),"content_gaps":content_gaps(own,rivals),
            "changes":changes(load_run(a.db,a.previous_run),own) if a.previous_run is not None else None,
            "ai_visibility":visibility(a.domain,json.loads(a.citation_samples.read_text(encoding="utf-8"))) if a.citation_samples else None,
            "opportunities":prioritize(keywords),
            "limitations":["Title and description coverage only","Lexical clusters, not embeddings","GSC first page only; impressions are not search volume","Citation samples are externally collected"]}
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
