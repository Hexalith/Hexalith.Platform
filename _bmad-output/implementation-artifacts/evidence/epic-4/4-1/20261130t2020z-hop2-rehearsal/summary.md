---
story: '4.1'
attempt_id: '20261130t2020z-hop2-rehearsal'
hop_2_gate: closed
mutation_authorized: false
---

# Story 4.1 isolated qualification follow-up

The Administrator approved isolated qualification and requested a separate bucket named `hexalith-valero-backups-qua`. The current Story 4.1 source, target and outstanding production decisions are in the [qualification packet](../20261130t1955z-hop2-preparation/summary.md).

## Scaleway destination

Created private `hexalith-valero-backups-qua` in `fr-par` in the dedicated `hexalith-velero-qualification` project. The bucket uses versioning and default AES256 encryption. The expiring runner principal has project-scoped IAM and bucket-policy object permissions scoped to the attempt prefix `qualification/story-4-1/20261130t2020z/`. An independent identity retrieved and compared the exact version of a synthetic encrypted write. Exact canary version deletion and absence passed. The runner credential is in owner-only custody outside Git. The production Velero bucket and cluster were outside the write scope. [Provider receipt](scaleway-qualification-bucket.json)

## Velero migration rehearsal

The isolated `v1.35.11` lane used the exact installed `v1.18.1` server/node agent and `v1.14.2` AWS plugin to create a Kopia backup. The first attempt showed that server-side apply of the authoritative 1.19 CRDs encounters a Helm conflict on `.spec.versions`. The retry used the documented client-side apply method, which configured all 13 CRDs. The pinned `v1.19.0` server/node agent and `v1.15.0` plugin restored the saved bytes into a different namespace. The endpoint for this lab was Moto. Include the chosen apply method, post-apply checks and the observed Helm ownership in the exact production change packet. [Conflict receipt](velero-server-side-apply-attempt.txt) · [Passing retry](velero-client-side-apply-attempt.txt) · [Velero 1.19 procedure](https://velero.io/docs/v1.19/upgrade-to-1.19/)

The second rehearsal used the dedicated Scaleway bucket with the live provider settings `fr-par`, path-style addressing and an empty `checksumAlgorithm`. On isolated Kubernetes `v1.35.11`, Velero `v1.18.1` with AWS plugin `v1.14.2` completed the Kopia backup. An independent identity retrieved and checksummed 25 exact AES256 object versions. On a separate isolated Kubernetes `v1.36.7` cluster, Velero `v1.19.0` with AWS plugin `v1.15.0` synced the backup, restored it into a different namespace and returned the original PVC bytes. Both clusters were removed. The runner removed 34 synthetic object versions and delete markers and verified the attempt prefix and bucket had no remaining current objects. The dedicated bucket was retained. Production backup-history and Restic disposition are still pending. [Source backup](scaleway-velero-source.txt) · [Independent readback](scaleway-velero-backup-readback.json) · [Target restore](scaleway-velero-target.txt) · [Fixture cleanup](scaleway-velero-fixture-cleanup.json)

## Calico production topology

The Ubuntu VM preparations verified the cloud image signature and checksums. The first VM launch stopped on a temporary PID file permission error. The retry produced no topology results. Both VM processes were cleaned up. The earlier exact-patch VXLAN/iptables proofs remain the tested boundary. A completed rehearsal on IPIP/BGP with IPVS remains required for production add-on approval. [Failed bootstrap](calico-vm-bootstrap-attempt.txt) · [VM retry](calico-ipip-ipvs-rehearsal.txt)
