"""Executable offline candidate entry points."""
import argparse
import json
from pathlib import Path

from common import encode
from harness import replay, run


def main():
    parser = argparse.ArgumentParser(description="Story 4.29 offline identity-event exporter candidate")
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="run the disposable two-stream component scenario")
    demo.add_argument("--workspace", type=Path, required=True)
    demo.add_argument("--evidence", type=Path, required=True)
    verify = commands.add_parser("replay", help="reconcile a synthetic evidence ledger independently")
    verify.add_argument("evidence", type=Path)
    verify.add_argument("--state", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "demo":
        args.workspace.mkdir()
        evidence = run(args.workspace)
        with args.evidence.open("xb") as output:
            output.write(encode(evidence) + b"\n")
        print(f"Recorded {len(evidence['samples'])} synthetic observations")
    else:
        if args.state.exists():
            parser.error("--state must name a fresh file")
        count = replay(json.loads(args.evidence.read_bytes()), args.state)
        print(f"Reconciled {count} synthetic observations")


if __name__ == "__main__":
    main()
