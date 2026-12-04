---
title: 'OQ-5.4-1 Platform host binding'
type: 'bugfix'
created: '2026-12-03'
status: 'done'
route: 'oneshot'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The runnable Platform Agents host always selects the fallback graph even when externally enrolled private roles are available. The programmatic installed graph does not wire the explicit HMAC provider on its own.

**Approach:** Bind the already implemented private graph in the executable only from explicit installed references. Reuse Platform custody, EventStore guard, and fail-closed availability ports. Test local composition without invoking or qualifying the live cohort. Return a detached, explicitly blocked replacement handoff when acceptance inputs are absent.

</frozen-after-approval>

## Implementation Notes

- The executable selects the existing private registrars, spool, worker and FR-34 graph only from explicit public references and mounted credentials, with the enrolled tenant-scoped guard. Without these references it continues to refuse.
- The bootstrap binds the existing Dapr-backed HMAC provider. Owning-process readiness rejects replay credentials shared with spool or recorder, including copied mount content.
- The change does not invent an authoritative tenant/actor/approver source, an authenticated transport admission context, or installed ACL/replica evidence. It does not change consumer availability or the accepted register.
- Local Release verification at the pinned owner sources passed 10 executable-bootstrap tests and 15 owning-process tests. The offline Host and Secrets verifier suites passed 23 and 41 Python tests respectively. No live phase or attempt reservation was performed.

## Review Triage Log

- Patched oversized timer delays, unchecked guard and subscriber credential mounts, and stale readiness after a bearer rotates during key reads.
- Patched startup ordering through the host lifecycle and covered the refusal with concurrent service startup. The explicit HMAC path's installed endpoints still require owner-tested qualification, not a local fake provider.
- Documented distinct replay and recorder bearer roles on a shared EventStore authority and the regular-file versus projected-secret mount requirements.
- The public profile's reference labels are not typed Dapr app IDs or credential locators. Reconciliation belongs to the exact installed launch inventory and signed enrollment, not an equality check of unrelated identity formats.
