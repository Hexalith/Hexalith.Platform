# Story 4.14 · Scaleway receipt archive preflight

**December 15, 2026 UTC · Authorization 22 · Read-only · Stage 1 held**

**Hold provisioning.** The proposed project name passed the visible project check. The audit evidence needed for a retention witness remains unresolved. The [sanitized observations](provider-preflight-20261215.json) cover the [December 14 package](provisioning/README.md) at [index](provisioning/review-index.json) SHA-256 `769ea34571d653f3cf2849ee9de3d520588c2de0cb51594f02b6dc8b5d1ef9d2`. This report is unsigned.

## What was observed

The documented Story 4.14 Administrator profile was used for four metadata GETs on the Scaleway API. The [project page](https://www.scaleway.com/en/developers/api/account/project), [export configuration](https://www.scaleway.com/en/developers/api/audit-trail/~endpoints) and [product catalog](https://www.scaleway.com/en/developers/api/audit-trail/events) returned HTTP 200 at 05:45:53 UTC. A second catalog read at 05:46:16 UTC checked methods across all products. Two public HTTPS HEAD requests covered the Paris service root and the proposed bucket. No event payloads, bucket contents, policy documents or cluster resources were read. No writes, signer enrollment, qualification tests or issuance occurred.

| Check | Finding | Limit |
|---|---|---|
| Organization | All four returned projects belonged to `473492ff-94c0-44dc-bc87-4f0bb3a463b7`. The existing project ID and name matched the [staging record](../../../../eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md#L447). | This comparison used project metadata only. Both existing stores remain excluded. |
| Project | Zero exact matches for `hexalith-s414-receipts` on the complete visible page. | Reconfirm before any creation decision. |
| Paris and proposed bucket | [Paris endpoint](https://www.scaleway.com/en/docs/object-storage/concepts/glossary/) returned HTTP 200. The proposed `hexalith-s414-receipts-fr-par` returned HTTP 404. | The label meets [published naming rules](https://www.scaleway.com/en/docs/object-storage/buckets/create-a-bucket/). Names are global. A public response cannot establish availability or reserve a name. |
| Quotas | [Published organization limits](https://www.scaleway.com/en/docs/organizations-and-projects/organization/organization-quotas/) list 25 projects. The [storage FAQ](https://www.scaleway.com/en/docs/object-storage/faq/) gives a default of 100 buckets per project. | Four visible projects fall below the published limit. Actual [account quota](https://www.scaleway.com/en/docs/organizations-and-projects/organization/manage-quotas/), remaining capacity and any exceptions are unverified. |
| Audit | Zero Paris export jobs. Across 27 products and 603 catalog methods, case and punctuation normalized, there were zero matches for `PutObject`, `GetObject`, `GetObjectRetention`, `PutBucketPolicy` or even `Bucket`. | Catalog coverage is insufficient to credit these events. No actual delivery test ran. |

## What the archive can rely on after qualification

- [Conditional writes](https://www.scaleway.com/en/docs/object-storage/objects/conditional-writes/) support create-only requests and a policy condition on the header. Require intake to enforce the exact registered key and `If-None-Match: *`. Review the actual condition and check conflicts before using it. [Permission mappings](https://www.scaleway.com/en/docs/object-storage/access-control/s3-iam-permissions-equivalence/) distinguish version reads and retention reads. They do not establish that access is confined to each approved version. Review that enforcement and TLS-only access separately.
- [Object Lock](https://www.scaleway.com/en/docs/object-storage/data-protection/object-lock/) supports default compliance retention. Require 2,592,000 seconds from each version’s actual write time. Read back the exact version, protection and bytes. Use [bucket-level SSE-ONE](https://www.scaleway.com/en/docs/object-storage/data-protection/sse-one/) as the candidate mapping for AES-256. An [older upload-header advisory](https://www.scaleway.com/en/docs/object-storage/troubleshooting/400-error-aes256/) concerns individual requests. Require encryption evidence for each version even when the upload succeeds.
- [Bucket policy rules](https://www.scaleway.com/en/docs/object-storage/access-control/bucket-policies/) preserve the organization owner’s power to edit or delete the policy. Keep that identity outside routine administration, jobs and signing. The worksheet’s routine Administrator denial cannot pass with the owner as that actor. Independently document owner custody and review policy changes.

## Audit decision

[Audit Trail exports](https://www.scaleway.com/en/docs/audit-trail/concepts/) cover the previous day, with one active configuration per region. A new export would affect organization-wide event handling. The absence of an export leaves destination choice open. It gives no evidence that the required operations would arrive before the witness signs.

[Cockpit request logs](https://www.scaleway.com/en/docs/object-storage/optimization-monitoring/monitor-usage/) document a transaction ID, operation, URI, time, project, bucket and status. The listed fields alone do not bind the authenticated principal and returned immutable version. The [previous recovery receipt](../../../implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/storage-custody-qualification.json) covers a separate workflow.

**Next Administrator decision.** Authorize an offline revision of the audit design only. Evaluate an independent collector that correlates request logs with protected intake and reader records, exact versions, actor, run, policy digest and outcome. Require an independent source for policy changes and check how to detect missing or unmatched events before signing. Keep the [verification requirements](provisioning/verification.draft.json) intact. If completeness cannot be demonstrated, keep the archive blocked. No audit destination or collector has been approved.

## Indicative storage cost

Using [Paris Standard Multi-AZ pricing](https://www.scaleway.com/en/pricing/storage/) as an example, €0.000022 per billable GB-hour for 720 hours gives €0.01584 for 1 GB, €0.1584 for 10 GB and €1.584 for 100 GB before tax. Started units are billed. Requests and ingress are included. Eligible egress beyond the monthly 75 GB allowance costs €0.01/GB. No unused allowance is assumed. [Audit Trail](https://www.scaleway.com/en/audit-trail/) base access is free and exported storage is chargeable.

These are storage examples, with no approved spending cap. Include retained versions beyond day 30, audit volume, collector costs, log retention and transfer in the actual budget. The draft has no automatic deletion. All 17 planned access checks, signed resource decisions, protected receipt trust and the [successor prerequisites](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#prerequisites-for-a-new-packet) remain open.
