"""Separate local availability from immutable comparisons. Refuse any conflicting ref."""
import json
from pathlib import Path
import sys

from replay import require


def normalized(data):
    for name, pair in data["roots"].items():
        for label, row in pair.items():
            for tag, commit in row.pop("directTags").items():
                require(commit in (None, row["builds"]), f"{name} {label} conflicting {tag}")
                print(name, label, tag, commit or "unavailable", file=sys.stderr)
    for version, release in data["releases"].items():
        for name, record in [("Builds", release), *release["owners"].items()]:
            commit = record.pop("localTag")
            require(commit in (None, record["commit"]), f"{version} conflicting {name} tag")
            print(version, name, commit or "unavailable", file=sys.stderr)
        print(version, "cached", release["tool"].pop("cached"), file=sys.stderr)
    return data


if __name__ == "__main__":
    print(json.dumps(normalized(json.loads(Path(sys.argv[1]).read_bytes())), indent=2, sort_keys=True))
