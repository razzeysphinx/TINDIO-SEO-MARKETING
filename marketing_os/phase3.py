import argparse
import json
from pathlib import Path
from .storage import load_run
from .orchestrator import run
from .providers import provider_from_env

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    parser.add_argument("--run", type=int, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--competitor-run", action="append", type=int, default=[])
    args = parser.parse_args()
    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    pages = load_run(args.db,args.run)
    competitors = {f"run:{i}":load_run(args.db,i) for i in args.competitor_run}
    print(json.dumps(run(pages,competitors,profile,provider_from_env()),indent=2))

if __name__ == "__main__":
    main()
