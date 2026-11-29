# Story 4.8 live admission evidence

Recorded 2026-11-24. The four seeded releases were resolved with `module_intake.py add`. Package SHA-256 values came from the exact `.nupkg` bytes on NuGet.org, using the package lists from the owners' GitHub release assets. Image digests came from Docker Buildx inspection of the owner-published release tags. The three Platform declaration copies and the Parties reference declaration matched the bytes fetched at the four owner tag commits. All four declarations report `additive`.

| Owner release | Packages pinned | Image indexes refused `attestation-missing` |
| --- | ---: | --- |
| EventStore 5.4.0 | 14 | `eventstore` |
| Tenants 8.0.4 | 5 | `tenants`, `tenants-api` |
| Memories 4.1.0 | 10 | `memories`, `memories-access-telemetry`, `memories-access-telemetry-clock`, `memories-domain-service`, `memories-mcp` |
| Parties 4.0.1 | 11 | `parties`, `parties-mcp`, `parties-ui` |

Ran `python3 -B eng/module_intake.py admit MODULE VERSION IMAGE` against the seeded manifest for each of the 11 image indexes, using the exact registry repository name recorded in the manifest. All exited 1, emitted `attestation-missing` on stderr and produced empty stdout. The manifest has `attestation: null` for these releases, so refusal occurs before an API lookup. A separate read-only lookup against the public GitHub attestation endpoint returned HTTP 404 for each of the 11 digests.

A temporary copy with an expected identity for EventStore also reached GitHub through `gh` and refused the absent bundle with `attestation-missing`.

## Public attestation

Verified the Liatrio AutoGov Policy Library build provenance using GitHub CLI 2.105.0. The CLI binary's archive matched the release checksum. The temporary input manifest recorded the public OCI digest, caller and cross-repository SHA-pinned reusable workflow. The verifier returned exit 0 and emitted the receipt below. [Build provenance](https://github.com/liatrio/autogov-policy-library/attestations/69042236), [public build](https://github.com/liatrio/autogov-policy-library/actions/runs/44271201977), [GitHub CLI release](https://github.com/cli/cli/releases/tag/v2.105.0).

```json
{
  "image": "ghcr.io/liatrio/autogov-policy-library",
  "subjectDigest": "sha256:7cc263bee55f986aeeb47758298eb5e62b7a82f81cd1251019e0f464170792f0",
  "certificate": {
    "issuer": "https://token.actions.githubusercontent.com",
    "runnerEnvironment": "github-hosted",
    "sourceRepositoryURI": "https://github.com/liatrio/autogov-policy-library",
    "sourceRepositoryDigest": "4dcb1b38fe18870031228ec65129235015ca80eb",
    "buildConfigURI": "https://github.com/liatrio/autogov-policy-library/.github/workflows/build.yaml@refs/heads/main",
    "sourceRepositoryRef": "refs/heads/main",
    "buildSignerURI": "https://github.com/liatrio/autogov-workflows/.github/workflows/rw-attest-image.yaml@d397979634bba731651d0cb0ae1bcb80d767216e",
    "buildSignerDigest": "d397979634bba731651d0cb0ae1bcb80d767216e"
  }
}
```

Four further invocations used the same image and changed one expected field at a time in the input manifest. Each exited 1 with empty stdout and `attestation-mismatch`.

| Changed manifest field | Mismatch diagnostics |
| --- | --- |
| Owner caller workflow | `buildConfigURI` |
| Source ref `refs/heads/Main` | `buildConfigURI`, `sourceRepositoryRef` |
| Reusable workflow path | `buildSignerURI` |
| Reusable workflow SHA | `buildSignerDigest`, `buildSignerURI` |

The final reviewed verifier reproduced the 11 seeded refusals, the public receipt, all four altered identity refusals, and the EventStore public no-bundle refusal.

As of 2026-11-24, the first successful Platform admission of a GitHub-attested Hexalith module image was pending.

## Hexalith release intake and admission, 2026-11-29

Appended four current owner releases with `python3 -B eng/module_intake.py add`. Each GitHub release tag resolved to the recorded owner commit. The release assets supplied the NuGet package IDs, and NuGet.org supplied the exact `.nupkg` bytes for hashing. Docker Buildx resolved the version tags and confirmed Linux amd64 and arm64 in every digest-pinned OCI index. The owner declaration bytes matched Platform's pinned provenance for EventStore, Tenants and Memories and the pinned Parties reference. All four declarations reported `additive`.

| Owner release | Owner release commit | Packages | OCI indexes |
| --- | --- | ---: | ---: |
| [EventStore 5.7.1](https://github.com/Hexalith/Hexalith.EventStore/releases/tag/v5.7.1) | `cc768bd17988dad90b8b2382fb65f1bf5bf26989` | 14 | 1 |
| [Tenants 8.1.1](https://github.com/Hexalith/Hexalith.Tenants/releases/tag/v8.1.1) | `5b97ef94de2d94f79da177817cfb8b9d371a6faa` | 5 | 2 |
| [Memories 4.1.5](https://github.com/Hexalith/Hexalith.Memories/releases/tag/v4.1.5) | `3662d5be96c8960ea09c83a93a7ea1df33762c7d` | 10 | 5 |
| [Parties 4.0.3](https://github.com/Hexalith/Hexalith.Parties/releases/tag/v4.0.3) | `11f8a6cba608ef79a5c8fe96c789c3fe6ab66b05` | 11 | 3 |

The Tenants and Parties publication runs succeeded for the exact owner commits. The version, source commit, NuGet package hashes and OCI index digests from each run's publication evidence matched the intake. [Tenants publication run](https://github.com/Hexalith/Hexalith.Tenants/actions/runs/45972540808), [Parties publication run](https://github.com/Hexalith/Hexalith.Parties/actions/runs/46136396327).

All 17 package entries for these owners in `eng/owner-packages.lock.json` matched the selected intake versions. The NuGet bytes matched both the intake SHA-256 and the lock's SHA-512 content hash.

Ran the following from the repository root against all 11 selected index digests. Each inspection matched the pinned OCI index digest and found both Linux architectures.

```bash
set -euo pipefail
jq -r '.modules[].releases[-1].images[] | [.name, .digest] | @tsv' eng/module-intake.json |
  while IFS=$'\t' read -r image digest; do
    docker buildx imagetools inspect "$image@$digest" --format '{{json .Manifest}}' |
      jq -e --arg digest "$digest" '
        .digest == $digest
        and .mediaType == "application/vnd.oci.image.index.v1+json"
        and any(.manifests[]; .platform.os == "linux" and .platform.architecture == "amd64")
        and any(.manifests[]; .platform.os == "linux" and .platform.architecture == "arm64")
      ' >/dev/null
  done
```

### EventStore live verification

GitHub CLI 2.106.0 ran from a temporary directory prepended to `PATH`. Before extraction, the archive `gh_2.106.0_linux_amd64.tar.gz` matched SHA-256 `a476449fa9625413c54a3734eded62e9e480e49f421ff08e7f3b3879c059a033` from the release checksum file. The checksum file also matched the SHA-256 published for that asset. [GitHub CLI release](https://github.com/cli/cli/releases/tag/v2.106.0).

Against the canonical manifest, `python3 -B eng/module_intake.py admit eventstore 5.7.1 registry.hexalith.com/eventstore` exited 0 and emitted this receipt after verifying GitHub's SLSA v1 build provenance. [EventStore release run](https://github.com/Hexalith/Hexalith.EventStore/actions/runs/46178297556), [GitHub attestation](https://github.com/Hexalith/Hexalith.EventStore/attestations/73513521).

```json
{
  "image": "registry.hexalith.com/eventstore",
  "subjectDigest": "sha256:53640586700a83a667faac4c43b6fd52f52fe30cdd38f91defc9e43bc6642088",
  "certificate": {
    "issuer": "https://token.actions.githubusercontent.com",
    "runnerEnvironment": "github-hosted",
    "sourceRepositoryURI": "https://github.com/Hexalith/Hexalith.EventStore",
    "sourceRepositoryDigest": "cc768bd17988dad90b8b2382fb65f1bf5bf26989",
    "buildConfigURI": "https://github.com/Hexalith/Hexalith.EventStore/.github/workflows/release.yml@refs/heads/main",
    "sourceRepositoryRef": "refs/heads/main",
    "buildSignerURI": "https://github.com/Hexalith/Hexalith.Builds/.github/workflows/domain-release.yml@29923b011061347e7f61ece16d59095889bde91a",
    "buildSignerDigest": "29923b011061347e7f61ece16d59095889bde91a"
  }
}
```

Re-ran admission against the same digest with a separate temporary manifest for each change. Each run exited 1, produced empty stdout and returned `attestation-mismatch` with the listed fields on stderr.

| Changed field | Altered value | Certificate fields named in refusal |
| --- | --- | --- |
| `workflow` | `.github/workflows/altered-release.yml` | `buildConfigURI` |
| `ref` | `refs/heads/Main` | `buildConfigURI`, `sourceRepositoryRef` |
| `buildsWorkflow` | `Hexalith/Hexalith.Builds/.github/workflows/altered-domain-release.yml` | `buildSignerURI` |
| `buildsSha` | `0000000000000000000000000000000000000000` | `buildSignerDigest`, `buildSignerURI` |

With `/usr/bin/gh` 2.46.0 selected on `PATH`, the canonical EventStore admission command exited 1 with empty stdout and `attestation-unverified` on stderr. The read-only probe `/usr/bin/gh attestation --help` also exited 1 and reported `unknown command "attestation" for "gh"`.

### Unattested release verification

Each digest below was refused by `admit` with exit 1, empty stdout and `attestation-missing` on stderr because its release records `attestation: null`. A separate unauthenticated request to each public owner's `/attestations/{digest}` endpoint for the `https://slsa.dev/provenance/v1` predicate returned HTTP 404.

| Owner release | Registry repository | OCI index digest | Public API |
| --- | --- | --- | ---: |
| Tenants 8.1.1 | `registry.hexalith.com/tenants` | `sha256:f3071c70769bb9f366ea09313ffc5102df74512a5de6fd5dab989b61c8dc664f` | 404 |
| Tenants 8.1.1 | `registry.hexalith.com/tenants-api` | `sha256:3abb43e67f2a3eb47bfad8bda24bca9641f339523929b09afc114b4302d768f3` | 404 |
| Memories 4.1.5 | `registry.hexalith.com/memories` | `sha256:fd4fb5fba49724ffb52d395dc55b82fc037688633d0a1c915859d94591dcba82` | 404 |
| Memories 4.1.5 | `registry.hexalith.com/memories-access-telemetry` | `sha256:71e2cbcf03c24f8d5ff46c51c094642c1a57f81710d54bde3f90faba8e82313a` | 404 |
| Memories 4.1.5 | `registry.hexalith.com/memories-access-telemetry-clock` | `sha256:041f51e9fbcedef4742e619257f838f73f388603792c3e9ddd63a453833e14d7` | 404 |
| Memories 4.1.5 | `registry.hexalith.com/memories-domain-service` | `sha256:ba26666b97940aebf215f5800ed9b8dd882b73ff037b7c2888ab6323ad819230` | 404 |
| Memories 4.1.5 | `registry.hexalith.com/memories-mcp` | `sha256:5f0129bb02168f8982f8cd57fad4806c9bf761b8aec72902f26ae8badf19d4ef` | 404 |
| Parties 4.0.3 | `registry.hexalith.com/parties` | `sha256:28dc46fce9d959cb128dd741ff27d3b9d8b8cc84700c3e36275640a342316380` | 404 |
| Parties 4.0.3 | `registry.hexalith.com/parties-mcp` | `sha256:7c9a8e9ddffeb7655c8208401de579f08fa748e054294be165639b89d8386093` | 404 |
| Parties 4.0.3 | `registry.hexalith.com/parties-ui` | `sha256:8acc2ad2a7f782659b6b2bc2eeafa2d7a5e9b2089341027a908e5cca6447ddcb` | 404 |

`python3 -B eng/module_intake.py --check` passed against Platform HEAD `862391e4d216f8f88493c860798e968da2522952`, preserving every prior release entry. `python3 -B eng/module_intake.py validate` passed with effective classification `additive`. `run-with-temp python3 -B eng/test_module_intake.py` passed all 25 tests.
