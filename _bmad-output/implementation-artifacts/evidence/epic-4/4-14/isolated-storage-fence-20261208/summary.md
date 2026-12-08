# Story 4.14 isolated storage fence rehearsal — 2026-12-08

The test ran locally with synthetic images, files and claims. It did not
contact `node1` or any live Kubernetes API. The candidate's renderer,
admission rules and live approval flags were not changed.

## Linux filesystem check

The [filesystem script](filesystem-lab.sh) ran in private mount and network
namespaces on Linux `6.6.87.2-microsoft-standard-WSL2`. It placed an immutable
attribute on the empty directory beneath the staging mount, not on the
encrypted filesystem. Directory creation returned `EPERM` while the synthetic
LUKS2 image was locked and again after the mount was removed and the mapper
closed. The uncovered directory remained empty. An unrelated directory
remained writable in both cases.

Mounting the encrypted XFS filesystem over the same protected directory
allowed a test file to be written and read. XFS project quota accounting and
enforcement were on. The file survived closing and reopening the synthetic
volume. This checks the storage fence and reopen mechanism, not a real host
reboot, managed unlock or custody. [Filesystem transcript](filesystem-lab.txt)

## OpenEBS provider check

The disposable Kubernetes `v1.36.7` lab ran OpenEBS LocalPV `4.6.0` with
helper `4.5.0`, pinned by OCI digest. The node only joined a Docker internal
network and published no API port. The kind node image was built from the
Kubernetes release and adapted to skip Docker DNS rewriting when an internal
network has no default route. API calls used the lab node's own native API.

With the staged volume locked, the staging claim got `ProvisioningFailed`,
remained `Pending`, had no PV and left the fallback directory empty. A separate
ordinary OpenEBS control claim bound and read back data. With the LUKS2 image
open and XFS mounted, the current candidate's two quota grace values of
`"0"` were rejected as `invalid format for limit grace`. OpenEBS 4.6 documents
`"0%"` as the spelling for zero grace. An in-place annotation update to the
disposable class did not bind the existing claim within that attempt's retry
window. [First provider attempt](provider-original-candidate.txt) · [OpenEBS 4.6 XFS quota reference](https://openebs.io/docs/user-guides/local-storage-user-guide/local-pv-hostpath/advanced-operations/xfs-quota/enable-xfs-quota)

With both values set to `"0%"` from the start, a fresh run reproduced the
locked-volume refusal and successful separate control. After unlock, a fresh
staging claim bound to a `Retain` PV matching its claim UID, backed by the XFS
mount. The pod wrote and read a file. A second control claim also bound and
passed write/read. Both labs cleaned up their owned nodes, mounts, mappings
and test workspaces. [Corrected provider script](provider-lab.sh) · [Corrected provider transcript](provider-corrected.txt)

This rehearsal is not evidence that the fence has been installed on
`node1`. Reboot, live mount ordering, off-host recovery, current live
controller identities and final foundation acceptance remain separate.
