"""Rehash both private captures and exercise only an in-memory withheld draft."""

import argparse
import os
import signal
import tempfile
from pathlib import Path

import handoff as previous
from handoff import EXPORTER, REFUSALS, REPO, preflight, render, withheld
from replay import load

from . import fixture, replay

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "evidence"
REPORT = EVIDENCE / "report.json"
INDEX = EVIDENCE / "preflight.json"
LEDGER = EVIDENCE / "ledger.json"
SECOND = EVIDENCE / "comparison.json"
AGENT = EVIDENCE / "provider.jar"
BINARIES = {
    "agent": AGENT,
    "gate": EVIDENCE / "gate.jar",
    "reader": EVIDENCE / "Pages.class",
}
LIMITS = [
    "Administrator review pending. Fixture 26.6.4 differs from historical 26.7.4. Staging equivalence remains open.",
    "One driver and disposable primary, no failover or xid wraparound. HTTP start-dev only.",
    "Only the selected browser and direct membership paths. Injected denial, duplicate admin write, deferred worker and rollback.",
    "Hibernate native-SQL keys only. Session persistence is checked separately at request xid plus one.",
    "Injected clock ties and controlled interleaving. No exporter, checkpoint, measurement or authorization.",
]
CLAIMS = {
    "request-continuation": ["invalid", "recovery"],
    "pending-and-late-writers": ["recovery", "permanent"],
    "async-and-error-transactions": ["recovery"],
    "reset-and-retention-loss": ["changed", "deleted", "reset"],
    "tied-pages": ["recovery"],
    "concurrent-commits": ["recovery"],
    "quiet-and-empty-cuts": ["recovery"],
}
OBSERVATIONS = {
    "request-continuation": (
        "Keycloak resumed the original login after rotation and refused missing, substituted, ambiguous and spent form proof.",
        "Other browser paths, brokers and cross-replica continuations remain open.",
    ),
    "pending-and-late-writers": (
        "After the worker aborted, both streams held at 1 across separate restarts. One retry closed both at 4. Withholding retry kept both at 1.",
        "The permanent-loss case ends at disposal. Uncontrolled dispatch and production recovery remain open.",
    ),
    "async-and-error-transactions": (
        "Audited membership, session changes and transaction receipts matched the outcome map through generation 9. Removing a mandatory event failed coverage at 10.",
        "Denial, rollback and the secondary write use fixture injections. Other producer paths remain open.",
    ),
    "reset-and-retention-loss": (
        "After each independent breach, restoring identical data and restarting the reader left old seals invalid. A complete new baseline allowed resumption.",
        "These are controlled SQL changes on one primary. Failover and retention policy remain open.",
    ),
    "tied-pages": (
        "Each stream crossed a tied boundary on pages of two with matching Hibernate and SQL keys.",
        "Timestamps were injected. A live partially unresolved tie group remains open.",
    ),
    "concurrent-commits": (
        "A membership and a logout commit during paging appeared in the following cut.",
        "Only the scheduled callbacks were exercised. Shared load and arbitrary interleavings remain open.",
    ),
    "quiet-and-empty-cuts": (
        "Both readers reached terminal pages at baseline, with the user stream quiet at 5 and both streams quiet at 8.",
        "This bounded read does not qualify long periods of inactivity or retention expiry.",
    ),
}
# Fixture-level observations cannot supply missing owner sign-off.
OPEN = set(previous.OPEN)


def binding_inputs(packet):
    run = packet["runs"]["recovery"]
    return dict(run, scope=run["cuts"][0]["scope"])


def bindings(packet):
    summary = binding_inputs(packet)
    rows = previous.bindings(summary)
    rows["2"]["provider"]["artifactPath"] = AGENT.relative_to(REPO).as_posix()
    # The historical fixture ended at quiet. Here the error and secondary
    # transactions form another complete cut before the contradiction probe.
    closed = [
        item["decision"]
        for item in summary["cuts"]
        if item["decision"]["status"] == "closed"
    ]
    rows["5"]["cursors"] = closed[-1]["ranges"]
    rows["4"]["outcomeMapping"] = {
        name: {
            "producer": path,
            "http": status if status is not None else "interrupted",
            "multiplicity": len(kinds),
            "events": kinds or "none",
        }
        for name, (path, status, kinds) in replay.MAP.items()
    }
    rows["4"]["effectWitness"] = (
        "Independent session and membership audit with per-attempt PostgreSQL transaction status"
    )
    return rows


def review_inputs():
    raw = [path.read_bytes() for path in (LEDGER, SECOND)]
    packets = [replay.parse(b) for b in raw]
    artifacts = {k: replay.digest(p.read_bytes()) for k, p in BINARIES.items()}
    comparator = load(fixture.BASE)
    fixed = {
        "version": "26.6.4",
        "keycloakImage": fixture.KC,
        "historical2674": comparator["keycloakImage"],
        "postgresImage": fixture.PG,
        "postgres": ["150015", "on", "on", fixture.CONNECTION_CHECK],
        "eventSettings": comparator["realmEventSettings"],
        "userFilter": fixture.FILTER,
        "expiration": 0,
        "replicas": 1,
        "witnessReadOnly": True,
        "writerListDenied": 403,
        "writerGateDenied": ["route", "verb"],
        "writerRoles": ["manage-users"],
        "comparator": replay.digest(fixture.BASE.read_bytes()),
        "declaration": "sha256:" + comparator["realmContract"]["declarationSha256"],
        "subject": "subject",
        "group": "ordinary",
        "client": "browser",
        "actor": "service-account-writer",
        "source": fixture.sources(),
        "javac": fixture.COMPILER,
        "provider": artifacts,
    }
    replay.check(fixture.PG == comparator["postgresImage"], "postgres")
    results = compare(*packets)
    primary = packets[0]
    reference = binding_inputs(primary)
    replay.check(
        reference["inventory"]["readerRuntime"].split()[:2]
        == ["openjdk", fixture.COMPILER.split()[1]],
        "reader-runtime",
    )
    captures = []
    for packet, buffer in zip(packets, raw):
        inventories = {}
        for case, run in packet["runs"].items():
            inv = run["inventory"]
            realm = inv["realm"]
            expected = dict(
                fixed,
                realm=realm,
                issuer="loopback/realms/" + realm,
                instance=realm + "-server",
                readerRuntime=reference["inventory"]["readerRuntime"],
                config=replay.canonical(
                    fixture.configuration(realm, "<private>", "<private>")
                ),
            )
            replay.check(
                replay.canonical(inv) == replay.canonical(expected), "disk-inventory"
            )
            inventories[case] = {
                "inventory": inv,
                "hooks": run["hooks"],
                "scope": run["cuts"][0]["scope"],
                "permitReuse": run["permitReuse"],
            }
        captures.append({"digest": replay.digest(buffer), "runs": inventories})
    rows = bindings(primary)
    rows["2"]["sourceInventory"]["runs"] = replay.canonical(captures)
    report = {
        "schema": "hexalith.identity-source.review.v3",
        "authorization": None,
        "runReady": False,
        "ratifiedMaximumMs": None,
        "frozenManifestSha256": None,
        "ownerReview": "pending",
        "captures": captures,
        "rows": rows,
        "uncovered": LIMITS,
        "recipe": replay.digest((ROOT / "README.md").read_bytes()),
        "results": results,
        "cases": {
            claim: {
                "demonstratedOffline": runs,
                "observed": OBSERVATIONS[claim][0],
                "open": OBSERVATIONS[claim][1],
                "ownerProof": "pending",
                "staging": "open",
            }
            for claim, runs in CLAIMS.items()
        },
    }
    return primary, report


def compare(first, second):
    results = []
    scopes = []
    baselines = set()
    hooks = first["runs"]["recovery"]["hooks"]
    for packet in (first, second):
        decisions = replay.replay(packet)
        for run in packet["runs"].values():
            replay.check(run["hooks"] == hooks, "hook-drift")
            scopes.append(run["cuts"][0]["scope"])
            for cut in run["cuts"]:
                if cut["label"] == "baseline" or cut["fresh"]:
                    identity = cut["scope"]["baseline"]
                    replay.check(identity not in baselines, "reused-capture")
                    baselines.add(identity)
        results.append(
            {
                case: [
                    dict(result, label=item["label"])
                    for result, item in zip(
                        values, packet["runs"][case]["cuts"], strict=True
                    )
                ]
                for case, values in decisions.items()
            }
        )
    for key in ("realm", "epoch"):
        replay.check(len({s[key] for s in scopes}) == len(scopes), "reused-capture")

    def transitions(result):
        return {
            case: [(v["status"], v["frontier"]) for v in rows]
            for case, rows in result.items()
        }

    replay.check(transitions(results[0]) == transitions(results[1]), "comparison")
    return results


def handoff(packet, report):
    packet = binding_inputs(packet)
    draft = preflight.load_json_file(EXPORTER / "preflight/attempt-manifest.draft.json")
    withheld(preflight.verify_manifest(draft, repo_root=REPO), 10)
    scope = {
        "runId": "offline",
        "attemptId": packet["scope"]["realm"].removeprefix("hx419-offline-"),
    }
    draft.update(scope)
    # Preflight independently rehashes the paths against the bytes we replayed.
    pins = {
        REPORT.relative_to(REPO).as_posix(): replay.digest(render(report)),
        LEDGER.relative_to(REPO).as_posix(): report["captures"][0]["digest"],
        SECOND.relative_to(REPO).as_posix(): report["captures"][1]["digest"],
        **{
            path.relative_to(REPO).as_posix(): packet["inventory"]["provider"][name]
            for name, path in BINARIES.items()
        },
    }
    replay.check(
        len(draft["pinnedInputs"]) == 10
        and draft["story429Candidate"]["keycloakImage"]
        == packet["inventory"]["historical2674"]
        and packet["inventory"]["keycloakImage"] == fixture.KC,
        "candidate-pins",
    )
    draft["pinnedInputs"].update(pins)
    rows = {}
    for number, binding in replay.parse(render(report["rows"])).items():
        (row,) = (r for r in draft["bindings"] if r["refusal"] == REFUSALS[number])
        binding["scope"] = scope
        claims = [key for key in binding if key != "scope"]
        claims.extend("producer:" + p for p in binding.get("producerPaths", []))
        if number == "5":
            claims.extend(set(report["cases"]) - OPEN)
        path = REPORT.relative_to(REPO).as_posix()
        entry = {
            "path": path,
            "sha256": pins[path],
            "scope": scope,
            "owner": "Administrator",
            "bindingSha256": replay.canonical(binding),
            "covers": sorted(claims),
        }
        rows[number] = {
            "refusal": row["refusal"],
            "binding": binding,
            "evidence": [entry],
        }
        row.update(rows[number], owner=entry["owner"])
    draft["providerIdentities"]["source"] = rows["2"]["binding"]["provider"]
    result = preflight.verify_manifest(draft, repo_root=REPO)
    gaps = {r["refusal"]: r["reasons"] for r in result["unresolvedBindings"]}
    withheld(result, 16)
    for number, row in rows.items():
        reasons = ["missing-offline-owner-evidence"]
        if number == "5":
            reasons += ["owner-proof-missing:" + name for name in sorted(OPEN)]
        replay.check(sorted(gaps[row["refusal"]]) == sorted(reasons), "handoff")
    return {
        "schema": "hexalith.story-432.fixture-handoff.v1",
        "ownerReview": "pending",
        "uncovered": LIMITS,
        "missingProof": sorted(OPEN),
        "pinnedInputs": pins,
        "rows": rows,
        "status": result["status"],
    }


# Verify and publish only report.json and preflight.json; evidence/status.json
# is a dated manual progress summary outside the verified outputs.
def verify(expected_digest):
    raw = REPORT.read_bytes()
    replay.check(replay.digest(raw) == expected_digest, "report-digest")
    packet, report = review_inputs()
    replay.check(raw == render(report), "report")
    replay.check(INDEX.read_bytes() == render(handoff(packet, report)), "index")


def write_durable(path, data):
    with path.open("wb") as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())


def sync_dir(directory):
    fd = os.open(directory, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def publish():
    terminated = []

    def defer(signum, _frame):
        terminated.append(signum)

    previous = {}
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        handler = signal.getsignal(sig)
        if handler != signal.SIG_IGN:
            previous[sig] = signal.signal(sig, defer)
    try:
        packet, report = review_inputs()
        raw = render(report)
        expected = replay.digest(raw)
        if terminated:
            raise SystemExit(128 + terminated[0])
        # The existing verifier hashes files at their actual repository paths.
        # Defer termination signals across replacement, verification and rollback.
        with tempfile.TemporaryDirectory(dir=EVIDENCE) as tmp:
            backups = {}
            for path in (REPORT, INDEX):
                if path.exists():
                    backup = Path(tmp) / ("old-" + path.name)
                    write_durable(backup, path.read_bytes())
                    backups[path] = backup
            replaced = []
            try:
                for path in (REPORT, INDEX):
                    staged = Path(tmp) / path.name
                    data = raw if path == REPORT else render(handoff(packet, report))
                    write_durable(staged, data)
                    replaced.append(path)
                    staged.replace(path)
                sync_dir(EVIDENCE)
                verify(expected)
            except BaseException:
                for path in reversed(replaced):
                    if path in backups:
                        backups[path].replace(path)
                    else:
                        path.unlink(missing_ok=True)
                if replaced:
                    sync_dir(EVIDENCE)
                raise
        if terminated:
            raise SystemExit(128 + terminated[0])
        return expected
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--expected-digest")
    mode.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    expected = args.expected_digest
    if args.generate:
        print(publish())
    else:
        verify(expected)
    print(
        "Validated offline evidence for rows 2, 4 and 5. All 12 owner gaps remain open."
    )
