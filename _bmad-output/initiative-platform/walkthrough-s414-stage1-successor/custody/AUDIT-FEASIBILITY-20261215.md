# Story 4.14 · Can the receipt archive prove what happened in time?

**Authorization 24 · December 15, 2026 · Public documentation review · Stage 1 held**

**Keep the Scaleway design on hold.** The current services support protected storage and useful request records. The reviewed documentation does not establish a complete, timely history of storage activity and owner changes. Changing storage providers alone would leave this problem open. No account, infrastructure, provider selection or approval changed in this review.

## Decision deadline

The [successor](../../../../eng/staging-foundation/staging_stage1_successor.py#L374) caps the signed window at the observation expiry. [Freshness](../../../../eng/staging-foundation/staging_stage1_prep.py#L49) is 15 minutes **from the start of target observation**. [Certificate and disposition expiry](../../../../eng/staging-foundation/staging_stage1_successor.py#L323) may shorten it. The [receipt checker](../../../../eng/staging-foundation/staging_stage1_receipt_trust.py#L274) must finish before both the signer-status and decision deadlines.

The [audit supplement](audit/README.md) proposes two complete intervals. The primary evidence must arrive before audit deposit and witnessing. Final evidence must arrive before disposition, with policy coverage through that decision. The synthetic model assumes an instantaneous final policy checkpoint. The provider would need to demonstrate a trustworthy end to the interval even when there were no changes. Polling a final configuration cannot exclude a brief change that was reversed.

The [confirmed design](receipt-configuration-review-20261214.json) requires independent audit and version readback. The stream and checkpoint design is an unsigned proposal. A different proof method needs explicit review against those same requirements. The [independent verifier boundary](../../../../eng/staging-foundation/CONTINUATION-PACKAGE.md#L190) still applies.

## Scaleway evidence assessment

| Requirement | What the public evidence establishes | Decision |
|---|---|---|
| Object request coverage | [Audit Trail integration](https://www.scaleway.com/en/docs/audit-trail/reference-content/resource-integration-with-adt/) explicitly excludes Object Storage. This agrees with the [earlier Paris catalog](provider-preflight-20261215.json). [Cockpit](https://www.scaleway.com/en/docs/cockpit/reference-content/cockpit-product-integration/) separately integrates storage logs. | Partial. Archive requests cannot be credited to Audit Trail. |
| Unique transaction and immutable version | [Request fields](https://www.scaleway.com/en/docs/object-storage/optimization-monitoring/monitor-usage/) include transaction ID, operation, URI, time, project, bucket and status. The list omits the authenticated principal and returned version. The reviewed pages do not establish that the transaction ID equals a response identifier available to both readers and intake. | Open. Require a documented one-to-one mapping for the creation, exact version read and retention read, with protected actor and version evidence. Never join on time and path alone. |
| Policy and privileged activity | [Supported endpoints](https://www.scaleway.com/en/docs/audit-trail/reference-content/adt-supported-endpoints/) cover IAM policy and rule updates and Cockpit exporter changes. The [organization owner](https://www.scaleway.com/en/docs/object-storage/access-control/bucket-policies/) retains bucket-policy powers. IAM changes and bucket-policy changes are distinct. | Blocked. No independent complete journal of bucket-policy, retention, versioning and encryption changes, including owner intervention, was established. |
| Completeness and time | [Audit Trail exports](https://www.scaleway.com/en/docs/audit-trail/concepts/) deliver the previous day’s events. [Cockpit exports](https://www.scaleway.com/en/docs/cockpit/how-to/manage-data-exports/) start after configuration and can be stopped. No reviewed guarantee establishes contiguous source sequences, coverage of quiet intervals, a final completeness marker or bounded delivery before both deadlines. | Blocked. A daily export cannot meet the window. An earlier query can contain individual events while later events are still in transit. |
| Independent retention | [Cockpit destinations](https://www.scaleway.com/en/docs/cockpit/concepts/) include external OTLP/HTTP receivers. The default seven-day log retention falls short of 30 days. [Compliance Object Lock](https://www.scaleway.com/en/docs/object-storage/data-protection/object-lock/) can protect received versions. | Candidate transport only. Establish separate destination control, interruption detection and at least 2,592,000 seconds of protection from each write. Locking a received record cannot reveal a missing one. |

## Alternatives under the same test

| Candidate | What improves | Remaining limit |
|---|---|---|
| Amazon S3 with CloudTrail | [S3 events](https://docs.aws.amazon.com/AmazonS3/latest/userguide/cloudtrail-logging-s3-info.html) cover bucket-policy changes and, with data events enabled, object and retention reads and writes. [Entries](https://docs.aws.amazon.com/AmazonS3/latest/userguide/cloudtrail-logging-understanding-s3-entries.html) identify callers and requests. AWS supports [separate log custody](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/best-practices-security.html). | [Delivery](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/how-cloudtrail-works.html) averages about five minutes without a guarantee. [Signed digests](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-validation-intro.html) are hourly and cover [files delivered](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-validation-digest-file-structure.html). An empty digest cannot establish that no event is still in transit. No timely closure demonstrated. |
| MinIO AIStor with an independent webhook | [Per-operation audit forwarding](https://docs.min.io/aistor/operations/monitoring/audit-logging/) provides an external collection option. | The provider documents possible permanent loss when the queue fills. An acknowledged subset cannot prove completeness. |
| Independently operated journal with committed receipts | A [verifiable write receipt](https://learn.microsoft.com/en-gb/azure/confidential-ledger/write-transaction-receipts) can prove that a particular record was committed. This is a candidate mechanism for the external registry. No service is selected. | It proves only recorded transactions. A journal outside the storage authority cannot attest to an operation it never saw. Source coverage and independent administration remain separate requirements. |

## Recommended next experiment

Keep the existing provider choice pending evidence. Model an independent registry that must acknowledge an operation before the worker can proceed and preserve the observed result before the next step. The independent reader must recover the exact committed version. Require a separate authority to attest to all effective control changes and the closure boundary. For the final decision, test an atomic check that the policy generation is unchanged while the protected disposition is recorded. Any source outside that control still needs independent coverage through disposition.

Use synthetic fixtures to compare a clean run with a run whose visible requests are identical but where a source omitted a privileged change. Both must remain unverified without an independent completeness guarantee. Also test a missing acknowledgement, uncertain commit, duplicate delivery, policy change during finalization and late evidence. No successful prototype can attest to the actual provider.

**Next Administrator action.** Authorize only the offline experiment above. No service enrollment, account review, provider contact, signing, object writes or Stage 1 activity. If no independently verifiable source covers privileged changes, leave provisioning blocked.

## Evidence needed from a provider

These questions are prepared for review only. No inquiry was sent.

1. Which response identifier matches the logged transaction ID for each of the three operations, and how are the authenticated actor and exact immutable version bound to it?
2. Which independent source covers owner and delegated changes to bucket policy, IAM, Object Lock defaults, versioning, encryption and export routing, including reversals and interruptions?
3. What proves every event through a specified cutoff has arrived, including a quiet interval? What is the delivery bound, and how are gaps, resets and outages signaled?
4. Can a separately controlled destination retain that proof for at least 30 days per version and prevent silent redirection by archive administrators?

Provider answers would need independent qualification under a later decision. All [17 planned checks](provisioning/verification.draft.json) remain outstanding. Prior credential fencing or expiry, independent observer custody, fresh issuance and authenticated readback, current recovery evidence and the [separate Stage 1 decision](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#prerequisites-for-a-new-packet) remain open.
