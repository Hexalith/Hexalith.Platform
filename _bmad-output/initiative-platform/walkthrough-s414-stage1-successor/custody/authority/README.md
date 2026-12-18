# Story 4.14 commissioned independent archive authority offline package

**Status: `design-commissioned-operationally-held`.** All operational authorization, provisioning, live qualification, credential issuance, Stage 1 (`00-access-cluster.yaml`), and Timesheets deployment flags remain `false` / `withheld`.

This directory holds the offline principal roster, complete effect-path coverage map, and independent verifier review checklist commissioned by the Administrator on **2026-12-18** under Platform's sole-operator model. It leaves all pinned historical files in `../provisioning/`, `../audit/`, `../registry/`, and `eng/staging-foundation/` unchanged.

## Contents

- [principal-and-coverage-map.draft.json](principal-and-coverage-map.draft.json) — 18 distinct proposed technical principals with disjoint key custody domains, signing namespaces, and execution environments; 6 complete effect-path coverage rows across all four required families; dual 30-day (`2,592,000 s`) `COMPLIANCE` retention domains; 900 s decision timing budget (`750 s` planned + `150 s` reserve); and all **17 carried-forward prohibited access checks** plus repeat conditional-write conflict, cross-authority fence, emergency-change, and bootstrap-termination controls.
- [verifier-review-checklist.draft.json](verifier-review-checklist.draft.json) — 8-area offline review checklist for the independent verifier (`VR-01` through `VR-08`), retaining `liveTestsRun: 0`, `verifierSignOff: null`, and null live evidence references until substantiated.
- [check_authority_package.py](check_authority_package.py) — stdlib-only offline validator (zero network, cluster, or credential access).
- [test_authority_package.py](test_authority_package.py) — offline unit test suite validating positive consistency and fail-closed refusals.

## Offline verification

Run from the repository root:

```sh
python3 -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/authority/check_authority_package.py
python3 -B -m unittest discover -s _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/authority -v
```
