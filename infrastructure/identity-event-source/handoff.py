"""Reproduce the three fixture evidence entries against the withheld Story 4.30 draft."""

import sys
from pathlib import Path

import replay

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
EXPORTER = ROOT.parent / "identity-event-exporter"
sys.path.insert(0, str(EXPORTER))
from preflight import verify_preflight as preflight

EVIDENCE = ROOT / "evidence"
REPORT = EVIDENCE / "report.json"
LEDGER = EVIDENCE / "ledger.json"
INDEX = EVIDENCE / "preflight.json"
AGENT = EVIDENCE / "provider.jar"
CLAIMS = {
    "request-continuation": ["held", "paged", "deferred"],
    "tied-pages": ["paged", "deferred"],
    "pending-and-late-writers": ["timeout", "held", "released"],
    "async-and-error-transactions": ["held", "released", "admin-only", "paged"],
    "concurrent-commits": ["held", "paged", "deferred"],
    "quiet-and-empty-cuts": ["baseline", "admin-only", "quiet"],
    "reset-and-retention-loss": ["changed", "retention", "reset"],
}


def bindings(packet):
    inventory = packet["inventory"]
    cuts = {cut["label"]: cut["decision"] for cut in packet["cuts"]}
    return {
        "2": {
            "provider": {
                "id": inventory["instance"],
                "artifactPath": AGENT.relative_to(REPO).as_posix(),
                "sha256": inventory["provider"]["agent"],
            },
            "issuer": inventory["issuer"],
            "realm": inventory["realm"],
            "images": {
                "keycloak": inventory["keycloakImage"],
                "postgres": inventory["postgresImage"],
            },
            "effectiveSettings": {
                "realm": inventory["config"],
                "storage": replay.canonical(inventory["eventSettings"]),
                "filter": inventory["userFilter"],
                "database": replay.canonical(inventory["postgres"]),
            },
            "replicas": {
                "count": inventory["replicas"],
                "instance": inventory["instance"],
            },
            "retention": "Expiry disabled through final fixture readback and disposal",
            "sourceInventory": {
                "inventory": packet["scope"]["inventory"],
                "hooks": replay.canonical(packet["hooks"]),
                "components": inventory["provider"],
            },
            "contentionAndFailover": "One disposable server and database, overlapping local commits, no failover",
        },
        "4": {
            "producerPaths": replay.PRODUCERS,
            "effectWitness": "Read-only membership and online session observations, transactional changes and rollback status",
            "outcomeMapping": {
                name: {
                    "producer": path,
                    "http": status,
                    "multiplicity": len(kinds),
                    "events": kinds or "none",
                }
                for name, (path, status, kinds) in replay.MAP.items()
            },
        },
        "5": {
            "producerPaths": replay.PRODUCERS,
            "generationEnrollment": "hx_enter before mutation under the realm row lock",
            "retainedReader": "JPA keyset pages matched to PostgreSQL projections on the same exported snapshot",
            "effectReadPath": "witness role, membership and persistent online sessions",
            "baseline": cuts["baseline"]["seal"],
            "epoch": packet["scope"]["epoch"],
            "streams": {"admin": "admin_event_entity", "user": "event_entity"},
            "cursors": cuts["quiet"]["ranges"],
        },
    }


def handoff(packet, report):
    draft = preflight.load_json_file(EXPORTER / "preflight/attempt-manifest.draft.json")
    scope = {
        "runId": "offline",
        "attemptId": packet["scope"]["realm"].removeprefix("hx419-offline-"),
    }
    draft.update(scope)
    pins = {
        p.relative_to(REPO).as_posix(): replay.digest(p.read_bytes())
        for p in (REPORT, LEDGER, AGENT)
    }
    draft["pinnedInputs"].update(pins)
    rows = {}
    for number, binding in bindings(packet).items():
        row = draft["bindings"][int(number) - 1]
        binding["scope"] = scope
        claims = [key for key in binding if key != "scope"]
        claims.extend("producer:" + p for p in binding.get("producerPaths", []))
        if number == "5":
            claims.extend(report["cases"])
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
    result = preflight.verify_manifest(draft)
    gaps = {r["refusal"]: r["reasons"] for r in result["unresolvedBindings"]}
    replay.check(
        result["unresolvedCount"] == 12
        and not result["runReady"]
        and not any(b.endswith(":source") for b in result["blockers"]),
        "preflight",
    )
    for row in rows.values():
        replay.check(
            gaps[row["refusal"]] == ["missing-offline-owner-evidence"], "handoff"
        )
    return {
        "schema": "hexalith.story-431.fixture-handoff.v1",
        "ownerReview": "pending",
        "pinnedInputs": pins,
        "rows": rows,
        "status": result["status"],
    }


def verify():
    report = preflight.load_json_file(REPORT)
    recipe = report["recipe"]
    replay.check(
        recipe["path"] == (ROOT / "README.md").relative_to(REPO).as_posix()
        and recipe["sha256"] == replay.digest((ROOT / "README.md").read_bytes()),
        "recipe",
    )
    packet = preflight.load_json_file(LEDGER)
    decisions = replay.verify(LEDGER, report["ledgerDigest"])
    results = [
        {"case": s["label"], "horizon": s["horizon"], **d}
        for s, d in zip(packet["cuts"], decisions, strict=True)
    ]
    replay.check(report["results"] == results and report["cases"] == CLAIMS, "results")
    replay.check(report["rows"] == bindings(packet), "bindings")
    for key in ("inventory", "hooks"):
        replay.check(report[key] == packet[key], "inventory")
    replay.check(preflight.load_json_file(INDEX) == handoff(packet, report), "index")


if __name__ == "__main__":
    verify()
    print(
        "Validated offline evidence for rows 2, 4 and 5. All 12 owner gaps remain open."
    )
