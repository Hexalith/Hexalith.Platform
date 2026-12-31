"""Reconstruct the SM-3 declarations from local Git objects. No fetch or checkout."""
import hashlib
import json
from pathlib import Path
import subprocess

PLATFORM = Path(__file__).resolve().parents[3]
ROOTS = {
    "Tenants": "504636632a8ceba53282adb728dddbbce5a241d4",
    "Parties": "eb242e26fec0f1c20308ccdae6d2083e65db72c0",
    "Folders": "f723767970d1ea83f8828ffbee76319eba575662",
    "Projects": "72e011864b3cce0a5c6162b1567131ae63604f4f",
    "Platform": "39bd15134c42c078ceacfea55f05c0286c969fee",
}
TECHNICAL = ("EventStore", "Memories", "McpCli")
MANIFEST = "module/hexalith.module-manifest.v2.json"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args])


def inventory():
    roots, modules = {}, {}
    for name, revision in ROOTS.items():
        repo = PLATFORM if name == "Platform" else PLATFORM.parent / name.lower()
        links = {}
        for line in git(repo, "ls-tree", revision + ":references").decode().splitlines():
            mode, _, sha, folder = line.split(maxsplit=3)
            if mode == "160000":
                links[folder] = sha
        direct = "".join(f"references/{key} {links[key]}\n" for key in sorted(links))
        roots[name] = {
            "revision": revision,
            "directCount": len(links),
            "directSha256": hashlib.sha256(direct.encode()).hexdigest(),
            "builds": links["Hexalith.Builds"],
            "platform": links.get("Hexalith.Platform", revision),
        }
        for owner in TECHNICAL if name == "Platform" else (name,):
            closure = {}
            pending = [owner.lower()]
            while pending:
                key = pending.pop()
                if key in closure:
                    continue
                path, sha = repo, revision
                if key != name.lower():
                    folder, = [f for f in links if f.lower() == "hexalith." + key]
                    path, sha = repo / "references" / folder, links[folder]
                raw = git(path, "show", f"{sha}:{MANIFEST}")
                module, = json.loads(raw)["modules"]
                identity = module["identity"]
                if identity["moduleId"] != key:
                    raise ValueError(f"{name} declared {key} with another identity")
                pending.extend(identity["dependencies"])
                life = module["lifecycle"]
                ready = {r["server"]: r for r in life["readiness"]}
                closure[key] = {
                    "revision": sha,
                    "manifestSha256": hashlib.sha256(raw).hexdigest(),
                    "dependencies": identity["dependencies"],
                    "servers": {s["appId"]: ready[s["id"]]["endpoint"]
                                for s in identity["servers"] if s["enabled"]},
                    "tasks": [t["name"] for t in life["tasks"]],
                }
                if key == owner.lower():
                    modules[owner] = {"workspace": name, "closure": closure,
                                      "profiles": module.get("tests", [])}
    return {"roots": roots, "modules": modules}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def verify(data):
    expected = inventory()
    require(set(data["roots"]) == set(ROOTS), "workspace set")
    for root, pins in expected["roots"].items():
        require(all(data["roots"][root][k] == v for k, v in pins.items()), root)
    require(set(data["modules"]) == set(expected["modules"]), "MVP set")
    owners, archives = set(), set()
    retained = {("Projects", "retry-source"), ("EventStore", "platform-source"),
                ("Memories", "runtime")}
    allocated = retained | {("Folders", "minimum"), ("McpCli", "minimum"),
                            ("Projects", "retry-minimum")}
    cleanup_fields = {"beforeDown", "resourcesBefore", "down", "afterDown"}
    for name, spec in expected["modules"].items():
        row = data["modules"][name]
        require(all(row[k] == v for k, v in spec.items()), name + " declaration")
        ci = row["ci"]
        require(ci["queriedHead"] == spec["closure"][name.lower()]["revision"], name + " CI source")
        require(row["sm3"] == "open" and ci["candidateReceipt"] is None, name + " disposition")
        if name == "Projects":
            require(ci["exactHeadRuns"] == 0 and "run" not in ci, name + " CI absence")
        else:
            require(ci["attempt"] == 1 and ci["event"] == "push" and ci["finalizer"] == "skipped"
                    and ci["conclusion"] == ("success" if name == "EventStore" else "failure"),
                    name + " ordinary CI")
            for archive in ci["archives"]:
                require(archive["id"] not in archives and len(bytes.fromhex(archive["sha256"])) == 32,
                        name + " archive")
                archives.add(archive["id"])
        profiles = {p["name"] for p in spec["profiles"]} or {"no-suite"}
        require(set(row["tests"]) == profiles, name + " profile coverage")
        first, *retries = row["isolated"]
        require(len(retries) == int(name in ("EventStore", "Folders")), name + " retry")
        for run in [first, *retries]:
            counts = [run[k] for k in ("succeeded", "failed", "skipped")]
            require(all(type(n) is int and n >= 0 for n in counts)
                    and sum(counts) == run["total"] > 0
                    and (run["exit"] == 0) == (run["failed"] == 0), name + " counts")
        for probe in row["tests"].values():
            require(first["endUtc"] <= probe["startUtc"], name + " order")
        for key, probe in [*row["tests"].items(), *row["additionalProbes"].items()]:
            require(probe["exit"] != 0, name + " unexpected pass")
            pair = (name, key)
            require(cleanup_fields.intersection(probe) == (cleanup_fields if pair in allocated else set())
                    and ("resultExtract" in probe) == (pair in retained), name + " receipt coverage")
            if pair not in allocated:
                continue
            before, down = probe["beforeDown"], probe["down"]
            owner = before["ownerRunId"]
            require(owner not in owners and owner == down["id"], name + " owner")
            owners.add(owner)
            remaining = down["remaining"]
            require(down["exit"] == 0 and remaining["isEmpty"] is True
                    and remaining["unverified"] is False
                    and all(remaining[k] == [] for k in ("resourceIds", "workspaceIds", "claimIds",
                                                         "processIds", "containerIds", "discoveryFailures"))
                    and probe["afterDown"] == [], name + " cleanup")
            if pair not in retained:
                require(before["cleanup"] == "complete", name + " prior cleanup")
            else:
                require(before["retention"] == "failure-retained" and owner in before["failureRunIds"]
                        and probe["resourcesBefore"]["workspaceIds"] == 1
                        and probe["resourcesBefore"]["claimIds"] == 21, name + " retention")
                result = probe["resultExtract"]
                bindings = result["bindings"]
                require(bindings["deadlines"]["startup"]["effectiveSeconds"] == 600
                        and bindings["deadlines"]["startup"]["override"]["state"] == "not-overridden"
                        and all(bindings["artifacts"][k]["state"] == "not-yet-populated"
                                for k in ("expected", "loaded")), name + " baseline")
                require(bindings["run"]["runId"] == owner
                        and bindings["run"]["environmentId"] == before["environmentId"]
                        and bindings["run"]["attemptId"] == before["attemptId"]
                        and bindings["candidate"]["classification"] == "baseline-only"
                        and result["terminal"]["outcome"] == "failed"
                        and result["terminal"]["cause"] == "startup-failure"
                        and result["retention"]["disposition"] == "released"
                        and result["retention"]["failureRunIds"] == [owner]
                        and result["retention"]["retainedResourceIds"] == []
                        and result["cleanup"]["failures"] == []
                        and result["cleanup"]["disposition"] == "complete"
                        and result["cleanup"]["leftoverResourceIds"] == [], name + " terminal")
    require(len(archives) == 10, "archive coverage")
    require(len(owners) == len(allocated), "cleanup coverage")
    require(len(data["lifecycle"]) == 2 and all(r["exit"] == 1 and "HXW009" in r["message"]
                                              for r in data["lifecycle"]), "lifecycle preflight")
    return len(owners)


if __name__ == "__main__":
    count = verify(json.loads(Path(__file__).with_name("observations.json").read_text()))
    print(f"7 open modules, {count} distinct local cleanup receipts. Offline consistency only.")
