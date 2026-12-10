import argparse
import json
from pathlib import Path
from .storage import load_run
from .integrated import integrated_run
from .approvals import decide, reviews
from .search_providers import search_from_env
from .providers import provider_from_env

def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="command",required=True)
    r=sub.add_parser("plan")
    r.add_argument("--db",required=True)
    r.add_argument("--run",type=int,required=True)
    r.add_argument("--profile",type=Path,required=True)
    r.add_argument("--competitor-run",type=int,action="append",default=[])
    r.add_argument("--query",action="append",default=[])
    r.add_argument("--console-json",type=Path)
    r.add_argument("--previous-run",type=int)
    r.add_argument("--approvals",required=True)
    d=sub.add_parser("review")
    d.add_argument("--approvals",required=True)
    d.add_argument("--id",required=True)
    d.add_argument("--decision",choices=["approved","rejected"],required=True)
    d.add_argument("--reviewer",required=True)
    l=sub.add_parser("list")
    l.add_argument("--approvals",required=True)
    a=p.parse_args()
    if a.command=="review":
        decide(a.approvals,a.id,a.decision,a.reviewer)
        return
    if a.command=="list":
        print(json.dumps(reviews(a.approvals),indent=2))
        return
    report=integrated_run(load_run(a.db,a.run),{str(i):load_run(a.db,i) for i in a.competitor_run},
        json.loads(a.profile.read_text(encoding="utf-8")),a.query,search_from_env(),
        console_rows=json.loads(a.console_json.read_text(encoding="utf-8")) if a.console_json else [],
        previous=load_run(a.db,a.previous_run) if a.previous_run is not None else None,
        ai_provider=provider_from_env(),approval_db=a.approvals)
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
