---
title: "Works Registry offline package review"
status: in-progress
interactive: false
review: high
baseline_revision: "673c7d4d2ec6a5a3de28a47273b5c0a42676b716"
---

Integration branch `feat/registry-13-27` (isolated Platform successor). Reports are on the existing board. No commits. All results are offline only. `qualifying=false`, `publication=withheld`, `allowedActions=[]`.

## Progress

- 13.24 in review. Both evidence manifests, all 16 paths and ten story inputs match. Recheck execution and gaps.
- 13.25, 13.26 and 13.27 pending in order. 13.18 blocked. 13.13 waiting.
- High review per story and at integration. Four independent perspectives plus a fresh sweep in slot-limited batches.

## Interim evidence

- The retained 13.24 patch hashes to `27434c1b73c6cdf919698848f6d774f531c922d9c87fa4981cf907a3e53c42d1`. Its 16-file manifest hashes to `602f113c9b01cbed27e40645d99bd89d78ca9090adeddf9c9e3bd1c13a0db48d`. Historical manifests `8f72bd5cf6e12e5169b60c92fd8248f2b847846dc22654c35fb32c3ba48ee62b` and `210af5a175dfdc51e6f9f64a453ee947ac5e5d690f22c41cf0034e7d1221aefc` passed. The two sets contain 272 + 52 − 28 = 296 distinct methods. Five audit controls and 919 product cases stay separate.
- The four NU1900 cases passed with six AMD64 and three ARM64 images under a private network namespace and inherited denial of listen. The previous probe compared 18 files but omitted the command. Four reviewers identified command handling, default Git transport, authority-test isolation, malformed publisher state and terminal refusal defects. Repairs are confined to `../builds-registry-13-24-review`. The previous worktree stays unchanged.
- Concurrent Platform HEAD `139ec1d37bb0341bd682a8451708e36c3c011558` adds LAN DNS only. The original ten hashes and all direct gitlinks still match.
- Ruling: Use existing Works `e509ba0644442ad62c91f2a83b6e92668e896c3f`, tree `068823f24e49c648a771da47c007c745aa5d5c83` for offline tests. This commit corrects both props and source-debug declarations over the board snapshot. Its G5 driver still selects the earlier Builds and EventStore. Keep successor checks distinct from a later accepted delivery.
- 13.25 independent input checks in progress. EventStore 7.6.0 tag points to `7642e92e54ded6f5337a0ab8f86929b34c1ce515`. The 13.22 control reproduced NU1903 on 18.1.1. The 13.21 retained verifier confirmed 128 checks and 27 refusals. The 13.23 comparator manifest remains `7785df42a9c9d82f09fbff85c41b13dc6717b12c3153f16ec725e0e12e5b06d1`.
- Platform advanced again to `56a614ee2f2e0675b19b752ea11ee4b381885b78`. Only LAN DNS files changed since baseline. All pre-existing story digests and direct references matched.
- 13.24 reviewed fixes now pass 25 release build and 29 adapter checks. Await final custody, staging and fixture comparisons. 13.25 signed, copied and source replays agree on 159 names. The seven Works staging changes preserve 919 cases. 13.26 reproduced automatic parity on both Works snapshots and now consumes that same staging action. No pin selection or activation.
- 13:09 UTC, 25 December. A concurrent 13.25 resume note appeared on the shared receipt. Preserve that note and the existing staging worktree. The final review chain uses **separate** `../builds-registry-13-24-final`, `../works-registry-13-25-final`, `../cicd-registry-13-26` and `../platform-registry-13-27`. Its evidence root is `$HOME/.local/state/epic13.L2V86rSb`. Treat attempts from any other run separately.
- The joined frozen creation passed 232 checks, including nine creation methods, 53 resolver and nine staging methods. A fresh sweep requires publisher identity and owned cleanup fixes. 13.25 passed 35 G5 verifier controls and 41 xUnit rows. The pre-sweep 13.26 render passed 14 distinct checks, 28 supporting tests and the original action and artifact sink. The canonical production reader refused the package report. Both joined consumer modes remain in progress. 13.27 preparation and the 13.18 worksheet remain unsigned.
- 13:27 UTC. Confirmed and repaired the Works transitive runtime and caller-index issues. The G5 repair passed 35 verifier controls and 41 .NET rows. The last Builds repeat passed 50 and nine CLI probes with no IP or listener calls. The final CiCd review checked the exact renderer setup, pinned toolchain, observed qualification run and delivery owner. The 15 standalone and 18 export checks overlap. Verifying one bound original ZIP through both joined modes, plus a separate nine-method regression and all 60 staging controls. The 13.27 repair must link the actual rebinding to all three cards.
