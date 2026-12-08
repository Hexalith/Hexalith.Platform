# Story 4.28 signed offline Administrator decision — local Calico baseline (Path B)

**Status: Signed and verified (2026-12-06). Calico network-policy hold lifted.** The Administrator's detached SSH signature on [decision.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-calico-baseline-20261206/decision.json) ([decision.json.sig](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-calico-baseline-20261206/decision.json.sig), [SHA256SUMS](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-calico-baseline-20261206/SHA256SUMS)) verified offline under namespace `hexalith-calico-baseline` for `jpiquot@itaneo.com` with pinned key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`:

- `decision.json` SHA-256: `9f97d6eec50a46f7e04f71cc5258e28135ec764759996aac1ea0e0291021250a`
- `decision.json.sig` SHA-256: `aa7c809429f4790664309213ce07f0886c7b5782f719d424b4b02e59aae9da29`

This is an **offline-only** disposition. It authorized **zero** live cluster reads, SSH sessions, traffic probes, policy edits, or custom Calico tiers. Only the Story 4.28 Calico network-policy hold is lifted; host placement/reservation, artifact/SBOM requalification, Rancher installation/import, named native credential/legacy cleanup, isolated restore, Story 4.28 completion, staging 4.14, and G1 remain held pending their separate signed decisions.

## Selected dispositions (Path B — zero-mutation closeout)

Signing this packet records the following five Administrator dispositions for Story 4.28, adopting the pinned Tigera Operator `v1.42.8` / Calico `v3.32.4` policy set as a **new local Calico baseline** (explicitly distinct from claiming equivalence to the Story 4.27 retirement baseline):

| Item | Code | Exact Administrator disposition |
| --- | --- | --- |
| Whisker pre-rollout evidence | `1A` | Accept the verified read-only offline replay of encrypted host receipt `host.json.age` from `s428-whisker-dig-timeout-20261205t161002832230z` under the hardened [timeout classifier](whisker_dns_timeout.py) as the pre-rollout transport baseline: running `whisker-backend` `/etc/resolv.conf` points to `169.254.25.10`, and both standalone UDP 53 (`321` B, exit `9`) and standalone direct TCP 53 (`145` B, exit `9`) timed out in-budget with no DNS reply. Historical `outcome.json.age` (`stopReason: tcp-dns-inconclusive`) remains immutable. Transport reachability only — live `TC=1` fallback remains intentionally unproven. No fresh read-only live re-check is required. |
| Whisker DNS (`calico-system.whisker`) | `2B` / `3C-as-is` | Do **not** deploy `Tier/platform-whisker-dns` or `NetworkPolicy/calico-system/platform-whisker-dns.whisker-to-nodelocal` under Story 4.28. Adopt the operator-generated `calico-system.whisker` policy as-is into the local Calico `v3.32.4` baseline. Record the observed `169.254.25.10:53` UDP/TCP timeout as a known non-blocking Whisker observability limitation (not a workload, control-plane, or Rancher dependency) and defer any future Whisker/NodeLocal DNS alignment to a separate operational follow-up outside Story 4.28. |
| Calico API server (`calico-system.apiserver-access`) | `3A-accept` | Adopt the operator-generated `calico-system.apiserver-access` policy (all-source ingress TCP `443, 5443, 8080, 10443` + explicit egress `Pass`) as the new local Calico `v3.32.4` baseline, preserving Kubernetes API aggregation (`Service:443 → Pod:5443`) and avoiding fragile custom earlier-tier overrides against operator reconciliation. This records explicit baseline acceptance without claiming retirement-baseline equivalence or live listener/reachability proof on `8080`/`10443`. |
| Goldmane (`calico-system.goldmane`) | `3B-accept` | Adopt the operator-generated `calico-system.goldmane` policy (ingress TCP `7443`, egress UDP `53` to selected DNS Pods + TCP to `default/kubernetes`, no Guardian egress) as the new local Calico `v3.32.4` baseline based on retained evidence (`emitFlows: false` in the historical mounted ConfigMap and absent Guardian Service). Add no Guardian egress. |
| DNS companion (`kube-system/calico-system.cluster-dns`) | `close` | Close with no action. Missing controller `ownerReference` is confirmed expected Tigera tiers-controller behavior. |

## Bound evidence and digests

All findings in this decision rest solely on the verified committed records and immutable private ciphertexts below:

| Evidence artifact | Exact SHA-256 / identity |
| --- | --- |
| Downstream workload cluster `kube-system` UID | `b5860674-1d1e-4a3b-b413-e1bb3b9a4557` |
| Pinned Tigera Operator `v1.42.8` image (Calico `v3.32.4`) | `sha256:db77b1299670e4978451c175fdcfb8f1aa3059a6ec1d2f3e139f463bc0de0474` |
| [Story 4.27 signed retirement result](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-27/s427-accept-20261130t1623z/result.json) | `4f3e49c841bd9d5fc48c7c461ee21f8afde680a782c4581fd497e23c668997c1` |
| [Story 4.1 signed Hop 2 closeout](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261202t1310z-hop2/summary.md) | `e7f690fbb6cb2131c0f2639c3f943adb18f8b59c2fcb750e1f84843cb0d54229` |
| Signed 4.1 Calico postflight (private custody binding) | `8887df9eb1f9784bbb84b9526af0f35412f0498b438b351887c86ac626799a15` |
| [4.28 native discovery summary](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-native-20261205t072931z/summary.md) | `07821edfda836527667b57eda3834793ec38da4476790ee58d353c3396c6d1a0` |
| [4.28 initial Calico follow-up summary](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-calico-20261205t074752985310z/summary.md) | `7cbedf876c27c90f3d0c01044eb96c7f38f199b8d59840ee94f9f5581f1e5366` |
| [4.28 five-GET investigation brief](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-calico-order-20261205t083342z/summary.md) | `17444568bc9f7c124cdff5dff3e213b8e36ac353ee28bc3f18c5888d7fa38f4f` |
| [4.28 port and peer review](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-calico-order-20261205t083342z/port-and-peer-review.md) | `95aed50ad1c52238c4eb9bc62011bbc6ad0b5f829465d8a43569a0c0692bf52d` |
| [4.28 offline Whisker DNS proposal (deferred, unapplied)](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-calico-order-20261205t083342z/whisker-dns-proposal.md) | `0a671ed86487cee9a1a06df0a370c79e6163014617d10317b9433eec33bfc95a` |
| Five-GET encrypted capture outcome (`s428-calico-order-20261205t083342z`) | `11b58bd559b73542828d8bff566359d6698a42edf906299d8f172b08ec1f8946` |
| Five-GET encrypted comparison (`s428-calico-order-20261205t083342z`) | `6a7e82aaf8e7b59759acf5de96b6f695e7c84d13b883e77e45182606fa24a962` |
| [4.28 Whisker transport check summary](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-whisker-dig-timeout-20261205t161002832230z/summary.md) | `df2a9bb15c32d0cc8b0cf7454261f9cde66785a1e377a66d36edca65e4917e17` |
| Whisker encrypted host receipt (`host.json.age`) | `6c8afe21ee147ea4562060835c7440eb02ee3fb36e9884f7cacde02b78642352` |
| Whisker encrypted outcome record (`outcome.json.age`) | `50d071dea2217f81a23cc05f1a1d3566354354f58893cd120600061b5c6767eb` |
| [Hardened local timeout classifier](whisker_dns_timeout.py) | `bf1d13e4025819510454e883e9e7f169548efb9020d9176e1958bdf753d40dfe` |

## Hold-release boundary (effective only after detached signature verification)

- **Released upon valid signature:** The **Story 4.28 Calico network-policy hold**. The pinned Tigera Operator `v1.42.8` / Calico `v3.32.4` policy set is adopted as the local Story 4.28 baseline. This unblocks offline preparation of the next Story 4.28 decisions: host placement/reservation ([RANCHER-PLACEMENT-ASSESSMENT.md](RANCHER-PLACEMENT-ASSESSMENT.md)) and K3s/Rancher Community `>= 2.15.3` artifact requalification ([Story 4.28 packet](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-deploy-rancher-and-register-the-existing-cluster-plan.md)).
- **Not authorized or released by this decision:**
  - Zero live Kubernetes API reads, SSH sessions, traffic probes, or cluster/host mutations.
  - No VM allocation, kubelet/host reservation change, private network/DNS/CA mutation, Rancher installation, cluster registration/import, named native certificate issuance, legacy `jpiquot` cleanup, or isolated management restore.
  - No Dapr mTLS, invocation ACL, or application network-policy change.
  - Story 4.28 completion, Story 4.14 staging foundation, and G1 remain gated.

## Signed sanitized decision payload (reference copy)

The verified signed record is retained in [decision.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-calico-baseline-20261206/decision.json) (`decidedAtUtc: 2026-12-06T10:31:00Z`), with detached signature [decision.json.sig](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-calico-baseline-20261206/decision.json.sig) and checksum ledger [SHA256SUMS](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-calico-baseline-20261206/SHA256SUMS). The reference payload template below is retained verbatim for audit continuity.

```json
{
  "schemaVersion": 1,
  "story": "4.28",
  "decisionId": "s428-calico-baseline-20261206",
  "mode": "offline-baseline-disposition",
  "path": "Path B (1A + 2B + 3A-accept + 3B-accept + 3C-as-is)",
  "approver": "Administrator",
  "principal": "jpiquot@itaneo.com",
  "pinnedKeyFingerprint": "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk",
  "signatureNamespace": "hexalith-calico-baseline",
  "decidedAtUtc": "<YYYY-MM-DDTHH:MM:SSZ>",
  "clusterIdentity": {
    "kubeSystemUid": "b5860674-1d1e-4a3b-b413-e1bb3b9a4557",
    "calicoVersion": "v3.32.4",
    "tigeraOperatorVersion": "v1.42.8",
    "tigeraOperatorImageDigest": "sha256:db77b1299670e4978451c175fdcfb8f1aa3059a6ec1d2f3e139f463bc0de0474"
  },
  "dispositions": {
    "whiskerPreRolloutEvidence": {
      "choice": "1A",
      "acceptedOfflineReplayOfAttempt": "s428-whisker-dig-timeout-20261205t161002832230z",
      "historicalOutcomeRemainsImmutable": true,
      "freshLiveReadOnlyCheckRequired": false,
      "scopeLimit": "transport-reachability-only; live TC=1 fallback remains intentionally unproven"
    },
    "whiskerDnsPolicy": {
      "choice": "2B / 3C-as-is",
      "deployPlatformWhiskerDnsTier": false,
      "adoptOperatorPolicyAsLocalBaseline": true,
      "knownLimitation": "Whisker egress to 169.254.25.10:53 (UDP and TCP) timed out; deferred as non-blocking observability follow-up outside Story 4.28"
    },
    "calicoApiserverAccess": {
      "choice": "3A-accept",
      "adoptOperatorPolicyAsLocalBaseline": true,
      "claimsRetirementBaselineEquivalence": false,
      "claimsLiveListenerOrReachabilityProof": false,
      "preservesKubernetesAggregationPath": "Service TCP 443 -> Pod TCP 5443"
    },
    "calicoGoldmane": {
      "choice": "3B-accept",
      "adoptOperatorPolicyAsLocalBaseline": true,
      "addGuardianEgress": false,
      "basis": "historical mounted ConfigMap emitFlows=false and absent Guardian Service in 4.27 inventory"
    },
    "calicoClusterDnsOwnerReference": {
      "choice": "close-no-action",
      "basis": "expected Tigera tiers-controller behavior"
    }
  },
  "evidenceSha256": {
    "4_27_result_json": "4f3e49c841bd9d5fc48c7c461ee21f8afde680a782c4581fd497e23c668997c1",
    "4_1_hop2_summary_md": "e7f690fbb6cb2131c0f2639c3f943adb18f8b59c2fcb750e1f84843cb0d54229",
    "4_1_calico_postflight_private": "8887df9eb1f9784bbb84b9526af0f35412f0498b438b351887c86ac626799a15",
    "4_28_native_summary_md": "07821edfda836527667b57eda3834793ec38da4476790ee58d353c3396c6d1a0",
    "4_28_calico_followup_summary_md": "7cbedf876c27c90f3d0c01044eb96c7f38f199b8d59840ee94f9f5581f1e5366",
    "4_28_calico_order_summary_md": "17444568bc9f7c124cdff5dff3e213b8e36ac353ee28bc3f18c5888d7fa38f4f",
    "4_28_calico_port_peer_review_md": "95aed50ad1c52238c4eb9bc62011bbc6ad0b5f829465d8a43569a0c0692bf52d",
    "4_28_whisker_dns_proposal_md": "0a671ed86487cee9a1a06df0a370c79e6163014617d10317b9433eec33bfc95a",
    "4_28_calico_order_outcome_age": "11b58bd559b73542828d8bff566359d6698a42edf906299d8f172b08ec1f8946",
    "4_28_calico_order_comparison_age": "6a7e82aaf8e7b59759acf5de96b6f695e7c84d13b883e77e45182606fa24a962",
    "4_28_whisker_transport_summary_md": "df2a9bb15c32d0cc8b0cf7454261f9cde66785a1e377a66d36edca65e4917e17",
    "4_28_whisker_host_json_age": "6c8afe21ee147ea4562060835c7440eb02ee3fb36e9884f7cacde02b78642352",
    "4_28_whisker_outcome_json_age": "50d071dea2217f81a23cc05f1a1d3566354354f58893cd120600061b5c6767eb",
    "whisker_dns_timeout_py": "bf1d13e4025819510454e883e9e7f169548efb9020d9176e1958bdf753d40dfe"
  },
  "liveOperationsAuthorized": false,
  "holdsReleased": [
    "story-4.28-calico-network-policy-hold"
  ],
  "holdsRetained": [
    "story-4.28-host-placement-and-reservation",
    "story-4.28-artifact-requalification-and-sbom-gate",
    "story-4.28-rancher-installation-and-import",
    "story-4.28-named-native-credential-and-legacy-cleanup",
    "story-4.28-isolated-management-restore",
    "story-4.28-completion",
    "story-4.14-staging-foundation",
    "g1"
  ]
}
```

### Detached signing and offline verification commands

```bash
# Sign with the pinned Administrator key (produces decision.json.sig)
ssh-keygen -Y sign -f <path-to-admin-signing-key> -n hexalith-calico-baseline decision.json

# Verify offline against the independently retained allowed_signers file
ssh-keygen -Y verify -f <path-to-allowed-signers> -I jpiquot@itaneo.com -n hexalith-calico-baseline -s decision.json.sig < decision.json
```

Once `decision.json` and `decision.json.sig` verify against the pinned Administrator key under `hexalith-calico-baseline`, record the signed decision digest in Story 4.28, lift the Calico hold, and proceed to offline preparation of the host placement/reservation and Rancher Community `>= 2.15.3` artifact-requalification packets.
