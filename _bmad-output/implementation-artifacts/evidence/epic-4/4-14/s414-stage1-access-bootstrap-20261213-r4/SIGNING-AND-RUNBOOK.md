# Story 4.14 Stage 1 unsigned decision

**HELD. Do not sign or execute this r4 packet.** Its observation expires before
the previous operational certificates. See the [Administrator handoff](README.md)
for the identity overlap, public evidence and exact recovery references.
Only 12 of 16 lookups support absence. The four ValidatingAdmissionPolicy
absence claims are withdrawn because the pinned collector queried
`validatingadmissionpolicys`. Repeating it cannot establish absence.

The pinned validator does not enforce the prior-credential hold. The plan's
`principalEvidence` uses December 12 qualification fingerprints. The
in-memory check clears neither the credential nor the collision hold.

## Offline inspection

Run this structural check from the repository root. Keep `--dry-run` in place.
It checks signer and artifact hashes without writing an authorization.

```sh
run-with-temp uv run .agents/skills/hexalith-sign-decision/scripts/sign_decision.py prepare --dry-run --window-hours 0.1 _bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213-r4
```

## Separate future attempt

1. Before refreshing, correct and verify the `validatingadmissionpolicies`
   endpoint in a separately reviewed successor. Independently verify prior
   credential expiry or fencing, current custody and separate observer access.
   Before any apply, require fresh authorized target and collision evidence
   for all 16 names. Match each exact operational certificate fingerprint
   to the verified issuance readback. Stop on any missing or
   mismatched CSR, unexpected grant, collision or target drift.
2. Run `prepare-stage1-draft` with that observation's inputs in a **new**
   decision directory. Review the four objects in `00-access-cluster.yaml`,
   the observer binding, and the [signed recovery requirements](../../../../../../eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md#public-recovery-attestation-for-stage-1).
   Bind a verified `currentRecoveryPoint` covering the entire proposed window.
   Refresh the evidence and regenerate if fewer than six minutes remain.
3. Only a separate Administrator decision on that new packet can authorize
   server dry-run and create-only submission of the four exact cluster grants.
   Follow the new packet's signing and verification procedure. Stop on any
   partial result. Require independent readback within the signed window.
   Revocations, later stages and application deployment remain outside scope.
