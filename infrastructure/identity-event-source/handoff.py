"""Reproduce the three fixture evidence entries against the withheld Story 4.30 draft."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

import fixture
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
SECOND = EVIDENCE / "comparison.json"
BINARIES = {
    "agent": AGENT,
    "gate": EVIDENCE / "gate.jar",
    "reader": EVIDENCE / "Pages.class",
}
BASE_REVISION = "fa4daf9260dec90721a64889d56fa4e27bee9a60"
REFUSALS = {
    "2": "isolated-source-unbound",
    "4": "effect-coverage-unproven",
    "5": "common-cut-unproven",
}
LIMITS = [
    "Administrator reconciliation required in Story 4.30. The unchanged historical candidate pins 26.7.4 (82a77884), while row 2 uses 26.6.4 (0aae0de7) for this fixture only.",
    "LOGIN and LOGOUT persist at request tx, online offline_user_session changes at tx+1. No atomic session/event guarantee.",
    "Single driver. Horizon+1 enrollment before snapshot creation, multiple replicas, failover, rolling load and recovery remain unproved.",
    "One disposable primary before 32-bit transaction ID wraparound. Read-only txid_current() assigns transaction IDs.",
    "Driver-seeded hx_request and client X-Fixture-Ticket. No independent continuation proof, attachSession, finishBrowserLogout, EventBuilder, LOGOUT_ERROR, login rollback or admin error.",
    "Only public selected methods. LogoutEndpoint.logout(), private logout(UserSessionModel, boolean), logoutConfirmGet, logoutToken and backchannel or brokered flows excluded.",
    "Synthetic after-commit split and lock pause with reader restart. No crash, lost callback, interruption, retry or uncontrolled background dispatch proof.",
    "Hibernate EntityManager native SQL (time, id) only. Keycloak entity mappings unverified.",
    "Fixed CASES, HTTP status and advisory lock 431 classify outcomes. Python witness guard, single-use hx_rollback, no live secondary event.",
    "Injected clock ties and duplicate-key tests only. No live partially unresolved tie group. Direct SQL fault probes restore state without a persistent breach latch.",
    "Offline probe only. No Story 4.29 adapter, SQLite state, export, sink, checkpoint or monitor. Fixed, non-contiguous closures, 256 events per stream, explicit terminal pages, native aliases, separate proof schema, scoped projections and transaction witnesses instead of effect timestamps.",
    "Outcome map differs from the model. Absent deletion and membership rollback emit nothing, rejected login emits LOGIN_ERROR. No general rollback error rule.",
    "start-dev and loopback HTTP. Ordinary group only, no admission groups or PKCE S256. No live access, appointment, measurement or authorization.",
]
OPEN = {
    "request-continuation",
    "pending-and-late-writers",
    "async-and-error-transactions",
    "reset-and-retention-loss",
}
CLAIMS = {
    "request-continuation": ["held", "paged", "deferred"],
    "tied-pages": ["paged", "deferred"],
    "pending-and-late-writers": ["timeout", "held", "released"],
    "async-and-error-transactions": ["held", "released", "admin-only", "paged"],
    "concurrent-commits": ["held", "paged", "deferred"],
    "quiet-and-empty-cuts": ["baseline", "admin-only", "quiet"],
    "reset-and-retention-loss": ["missing", "bypass", "changed", "retention", "reset"],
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
            "retainedReader": "Hibernate EntityManager native-SQL keyset pages (time, id) matched to PostgreSQL projections on the same exported snapshot",
            "effectReadPath": "witness role, membership and persistent online sessions",
            "baseline": cuts["baseline"]["seal"],
            "epoch": packet["scope"]["epoch"],
            "streams": {"admin": "admin_event_entity", "user": "event_entity"},
            "cursors": cuts["quiet"]["ranges"],
        },
    }


def withheld(result, count):
    replay.check(
        result["unresolvedCount"] == 12
        and result["runReady"] is False
        and result["pinnedInputsVerified"] == count
        and result["status"] == "WITHHELD_INCOMPLETE_EVIDENCE"
        and result["story414HoldsIntact"] is True
        and result["detachedAuthorizationUnset"] is True
        and result["ratifiedMaximumMs"] is result["frozenManifestSha256"] is None
        and result["monitorAppointment"]["status"]
        == "PENDING_ADMINISTRATOR_APPOINTMENT"
        and result["monitorAppointment"]["appointed"] is False
        and result["placementReconciliation"]
        == {"verified": False, "status": "UNRESOLVED_PLACEMENT_PENDING"}
        and (count == 10 or not any(b.endswith(":source") for b in result["blockers"])),
        "preflight",
    )


def handoff(packet, report):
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
        LEDGER.relative_to(REPO).as_posix(): report["ledgerDigest"],
        SECOND.relative_to(REPO).as_posix(): report["freshRebuild"]["disposableComparisonDigest"],
        **{
            path.relative_to(REPO).as_posix(): report["inventory"]["provider"][name]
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
    for number, binding in bindings(packet).items():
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
        "schema": "hexalith.story-431.fixture-handoff.v1",
        "ownerReview": "pending",
        "uncovered": LIMITS,
        "missingProof": sorted(OPEN),
        "pinnedInputs": pins,
        "rows": rows,
        "status": result["status"],
    }


def compare(packet, second):
    def timeline(p):
        return [(d["status"], d["frontier"]) for d in replay.replay(p)]

    replay.check(
        packet["scope"]["realm"] != second["scope"]["realm"]
        and packet["scope"]["epoch"] != second["scope"]["epoch"]
        and packet["hooks"] == second["hooks"]
        and timeline(packet) == timeline(second),
        "fresh-rebuild",
    )
    varying = {"realm", "instance", "issuer", "config"}
    for record in (packet, second):
        inv = record["inventory"]
        realm = inv["realm"]
        replay.check(
            inv["instance"] == realm + "-server"
            and inv["issuer"] == "loopback/realms/" + realm
            and inv["config"]
            == replay.canonical(fixture.configuration(realm, "<private>", "<private>")),
            "fresh-config",
        )
    replay.check(
        {k: v for k, v in packet["inventory"].items() if k not in varying}
        == {k: v for k, v in second["inventory"].items() if k not in varying},
        "fresh-inventory",
    )


def review_inputs():
    primary, comparison = LEDGER.read_bytes(), SECOND.read_bytes()
    packet = replay.parse(primary)
    return packet, generate(
        packet, replay.parse(comparison), replay.digest(primary), replay.digest(comparison)
    )


def generate(packet, second, ledger_digest, comparison_digest):
    compare(packet, second)
    inv = packet["inventory"]
    baseline = replay.load(fixture.BASE)
    fixed = {
        "version": "26.6.4",
        "keycloakImage": fixture.KC,
        "historical2674": baseline["keycloakImage"],
        "postgresImage": baseline["postgresImage"],
        "postgres": ["150015", "on", "on"],
        "eventSettings": baseline["realmEventSettings"],
        "userFilter": fixture.FILTER,
        "expiration": 0,
        "replicas": 1,
        "witnessReadOnly": True,
        "writerListDenied": 403,
        "writerGateDenied": ["route", "verb", "reuse"],
        "writerRoles": ["manage-users"],
        "comparator": replay.digest(fixture.BASE.read_bytes()),
        "subject": "subject",
        "group": "ordinary",
        "client": "browser",
        "actor": "service-account-writer",
    }
    replay.check(
        fixture.PG == baseline["postgresImage"]
        and replay.canonical(fixed) == replay.canonical({k: inv.get(k) for k in fixed}),
        "fixture-settings",
    )
    replay.check(inv["source"] == fixture.sources(), "disk-source")
    replay.check(
        inv["provider"]
        == {k: replay.digest(p.read_bytes()) for k, p in BINARIES.items()}
        and inv["javac"] == fixture.COMPILER,
        "artifacts",
    )
    if inv["retainedBuildReport"] is not None:
        replay.check(
            inv["retainedBuildReport"] == fixture.BUILD_REPORT
            and inv["provider"] == fixture.retained_build(),
            "retained-build",
        )
    control = second["cuts"][0]
    results = [
        {"case": s["label"], "horizon": s["horizon"], **s["decision"]}
        for s in packet["cuts"]
    ]
    final = packet["cuts"][-1]
    events = replay.flatten(final)
    observed = {path: [] for path in replay.PRODUCERS}
    for op in final["operations"]:
        name = op["op"]
        observed[op["path"]].append(
            {
                "operation": name,
                "outcome": replay.CASES[name],
                "generation": op["generation"],
                "http": final["effects"][name]["status"],
                "eventKinds": [e["kind"] for e in events if e["op"] == name],
            }
        )
    recipe = ROOT / "README.md"
    return {
        "schema": "hexalith.identity-source.review.v2",
        "scope": "Offline single-realm component only, with fixture dispatch and timestamp injection",
        "authorization": None,
        "ratifiedMaximumMs": None,
        "runReady": False,
        "ownerReview": "Administrator pending",
        "baseRevision": BASE_REVISION,
        "ledger": LEDGER.name,
        "ledgerDigest": ledger_digest,
        "recipe": {
            "path": recipe.relative_to(REPO).as_posix(),
            "sha256": replay.digest(recipe.read_bytes()),
        },
        "buildSha256": inv["source"]["fixture.py"],
        "cases": CLAIMS,
        "rows": bindings(packet),
        "results": results,
        "observed": observed,
        "inventory": inv,
        "hooks": packet["hooks"],
        "uncovered": LIMITS,
        "freshRebuild": {
            "compiledDuringCapture": inv["retainedBuildReport"] is None,
            "disposableComparisonDigest": comparison_digest,
            "distinctRealm": True,
            "sameFrontiersAndStatuses": True,
            "sameProviderBytes": True,
            "sameTransformedClasses": True,
            "membershipControl": {
                "before": second["baselineMembership"][0],
                "after": second["baselineMembership"][1],
                "baselineSeal": control["decision"]["seal"],
                "changes": control["changes"],
            },
        },
    }


def render(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def verify(expected_digest):
    raw = REPORT.read_bytes()
    replay.check(replay.digest(raw) == expected_digest, "report-digest")
    packet, report = review_inputs()
    replay.check(raw == render(report), "report")
    replay.check(INDEX.read_bytes() == render(handoff(packet, report)), "index")


def publish():
    packet, report = review_inputs()
    raw = render(report)
    expected = replay.digest(raw)
    # The existing verifier hashes files at their actual repository paths.
    # Preserve the old pair until both replacements have passed readback.
    with tempfile.TemporaryDirectory(dir=EVIDENCE) as tmp:
        backups = {}
        for path in (REPORT, INDEX):
            if path.exists():
                backup = Path(tmp) / ("old-" + path.name)
                backup.write_bytes(path.read_bytes())
                backups[path] = backup
        replaced = []
        try:
            for path in (REPORT, INDEX):
                staged = Path(tmp) / path.name
                staged.write_bytes(
                    raw if path == REPORT else render(handoff(packet, report))
                )
                staged.replace(path)
                replaced.append(path)
            verify(expected)
        except BaseException:
            for path in reversed(replaced):
                if path in backups:
                    backups[path].replace(path)
                else:
                    path.unlink(missing_ok=True)
            raise
    return expected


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
