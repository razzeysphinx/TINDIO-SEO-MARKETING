import argparse
import json
from pathlib import Path
from .audit import audit

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("html", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.html.read_text(encoding="utf-8")), indent=2))

if __name__ == "__main__":
    main()
