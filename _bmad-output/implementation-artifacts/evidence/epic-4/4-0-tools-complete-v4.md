---
prepared_at: '2026-11-29'
classification: 'sanitized tool and runtime digest inventory; full tools and binaries stay outside Git'
---

# Story 4.0 `tools-complete-v4` and Staged Runtime Inventory

Sanitized SHA-256 inventory for the Story 4.0 refresh runtime (`~/hexalith-recovery-evidence/4-0/runtime/`, mode `0700`) and toolset (`~/hexalith-recovery-evidence/4-0/tools-complete-v4/`, mode `0700`, no `RID` file). Contains zero credentials, keys, tokens, or row payloads.

## Pinned External Controls

| Control | Digest / Identity |
| --- | --- |
| Scaleway bucket policy (`s3://hexalith-recovery-points`) | `2beba1eaa291d98e75ce8cfd6b5211d7358a85c5404cc52e5699c4d3fc48e1a8` |
| Single-signer trust root (`allowed_signers.template`) | `77df53775f890a393578cb5480512b532ef730bcc854a2bf1d4cdd9bb1d77247` (`jpiquot@itaneo.com`, `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`, namespace `hexalith-recovery`) |
| Approved Memories quiescence/resume playbook | `61a7766e4d21a411a02f12edf38cc662d1950b54036a7dc3c09ddc7623ca20d5` |
| Administrator `age` SSH recipient pubkey (`~/.ssh/id_ed25519_git_signing.pub`) | `1eb59a1bd7db64d2ea0dfcb969286c506ccde400183215f3f95be00c73d4c989` |
| Workstation readback `age` SSH recipient pubkey (`~/.config/hexalith/agent-readback.pub`) | `cf6eac6b2db3ff2acc8d660ba5f3f973102dc54f66704e5f3f048f29469f72d2` |

## Staged Runtime Binaries (`~/hexalith-recovery-evidence/4-0/runtime/`)

| File | Version | SHA-256 |
| --- | --- | --- |
| `bin/kubectl` | `v1.34.12` | `90b7b9058ffeb5c10710bb1c73f541eaf426fb1b4e87df435db669de9a2564a2` |
| `bin/age` | `v1.3.2` | `eb7dd1b518f0a307c99cd97782623c5321da049154b04acd2d98d21aa7bc9b2c` |
| `bin/age-keygen` | `v1.3.2` | `0a0009db842259d6717f7eeb30acb6b90d2a2eb924c6acd0a0db0ca1f1537899` |
| `SHA256SUMS` | manifest (`0600`) | `e3d3610a884a7a202eccfcb111b2be18e46bc1221bc798df80dd0c40e48f5f0b` |

Staged Python runtime: `uv` virtual environment (`runtime/venv/bin/python`, CPython `3.12.13`) with `boto3==1.44.13` / `botocore==1.44.13`.

## Staged Toolset (`~/hexalith-recovery-evidence/4-0/tools-complete-v4/`)

- **`SHA256SUMS`** (mode `0600`, not listed in itself): `e1498b27dc998fd845249a70610f01226ae2ad4687fc1f5ae89580e0c32e4e32`
- **File count:** 50 checksummed files (`0700` on `.sh`, `0600` on all others; `RID` absent in staging).
- **Verification:** `sha256sum --check --strict SHA256SUMS` (50/50 OK) and `test_tools_v4.py` (13/13 OK).

| File | SHA-256 |
| --- | --- |
| `allowed_signers.template` | `77df53775f890a393578cb5480512b532ef730bcc854a2bf1d4cdd9bb1d77247` |
| `bao_caps.py` | `8d8888ad19f1a58c3874ba671a017c04d027623da15806d31b4e1cb141ba5fa8` |
| `bao_capture.py` | `4c42ca99e0113298652993f3a4c96ef53b1bc61c61524f8185c5b028a916e6d7` |
| `bao_inventory.py` | `d427367dbe5ab76e3545de37dac4701c3a70e0599f1b4cb05b7773c094e66d67` |
| `bao_restore.py` | `71767ecdf54a94422a86d9183236c809bad7b07fe22a86270e1252cf7b388a36` |
| `bao_target.py` | `2276d557df76879cfe1c9d567dc6ec37dd4c0c944ee2254ceba63ab2937a8009` |
| `baolib.py` | `1d297bf9e823a17aa04526b49ca1d3f6a38d64a7b8722fc91a3ff0f187488005` |
| `barman-cloud-v0.15.0-pinned.yaml` | `484a27e278f5f39d8ab922fe2b0fa7f5dfabf96e60e7587a8c34599322283423` |
| `cleanup_check.py` | `d9da1d2d7c02c17cd5999030079a38d8354810d81ec85fef67d4425301b7be18` |
| `cleanup_record.py` | `58bc7656e0f00eaeeb34685482744009e52609baf6de1eb305f8866bc4f5b9ef` |
| `final-run-order.sh` | `835d98788c8424c4e5f601dd0bd7d874d56c0230382e508e4bade060449d7938` |
| `gate.py` | `5ecdf818e142837fe549115682d7bdc3be5de2668f6ed7b98305018b310d2e80` |
| `iso.py` | `54e105713eec7a03a54ea1af63ccd04734d5c9c0d562e6079882da7831951a97` |
| `iso_mem.py` | `e3eade61af835906cd095661d13f95345dd49f4ac60f0bdf2d366a6c18061e35` |
| `k8s40.py` | `6d2d3f76796ab627b3b8c9d3e9f1bc0e5b07636df18cdb5b3c755d86fc900328` |
| `kc_app.py` | `a69b468181ec56f451b5b1aca75106979225a086a6bb5c011ba8f7ceeeb8d127` |
| `kc_capture.py` | `6e029770a50b4048c86ee660a716486ebf87ff491c2ee38ae9eff4d41b7d4167` |
| `kc_inventory.sql` | `4d3f057d66220552ed0b0047cd196622e1e784764e9444a1556f214b843a9bf6` |
| `kc_live_enable.py` | `c99f8617fdd2ceccb9fd2c5ce6d02b485fc3ae66e33be9408b69ca548e206eb8` |
| `kc_oidc.py` | `7782f0da167d3411622cc4fc7c5e24e939902f4856039ebd2f0ddaa16799aab0` |
| `kc_restore.py` | `a5ac055cd5e8df2d6ffee97c40a8717d7203d33eaa9a850c33da166b80723706` |
| `kc_verifier_bootstrap.py` | `9881f7b8fc0341b3eb6ad65b7b8aebf3029b3fba056de0e7ab926ef1c6581cbe` |
| `kc_verify_db.py` | `55ed018a46f87b9638b86a016ced5608f9c585e76e47c719eb989a94c97e0c75` |
| `manifest.py` | `373f2d12de80ef991ad5b0b6a22610fdba2157cdc85c11fb68a0babb8a613325` |
| `mem.py` | `6c79ded4a3048bcb4341fa972ce9232e6f1fd2b0e1c0a0c8f720e341820074a8` |
| `openbao-source-ca.crt` | `01231c6395314bcea87f77f4f0af07e1ced943688969cb4cc39b781c79da8e98` |
| `policy.py` | `c2457a02c6a7512ade03e8ffde0b59848895ff1b20c1377bc7c2138fbe4d57e0` |
| `precheck.py` | `315cbebc3d813d9de3820688120a0b67fde42b4ae75d7a74363b00ad4e74b16b` |
| `preflight.py` | `634e426300350fabbcd4b2756650e98348cf704c7fc4876891fdb0157521dab3` |
| `proofs.py` | `af67511eafc01fbdebcadb7ec651011446d7c3cb895a0d23f3200e811651f122` |
| `recovery_adapters.py` | `3a41b15b273b9cc533b17532c837c4366ac12dcd9206911c4136a4925093bdb1` |
| `s40lib.py` | `a557cab80dc034903bec56ba416fc976027e7f1fc273f0c720b5afd2c7cdfd4b` |
| `s40verify.py` | `becea2752beb53d417b8d7b590ca6e3d3f018827f700660e787cdf7883ef88fb` |
| `sign.sh` | `a13971fb8d8f78ba2926ac0cd23d2caa1cca5dd9657ca4d0a1f983f651d9348e` |
| `target_identity.py` | `985473d2d934e0771b5e3fe302172977a297f21eee0099e8e91111ac27fb7b58` |
| `telemetry_capture.py` | `9da422b9f7aadada823ff24a2caa0f7d9bfc8292fe633b16e71f48226d0e683e` |
| `telemetry_fence.py` | `94579fcc46c67e9228d9a7b7b6e300e646619e08ac66819589e0726cfebc807b` |
| `telemetry_input.py` | `87bc8b7ecc7a0ec5266a03af7db103902dba864e7c10c49b8a604c705e71fea5` |
| `telemetry_isolation.py` | `a61f689891c7bfa8d1229b37950da71f18d21d485454719b1a8b001aaf1a88a5` |
| `telemetry_postgres_adapter.py` | `afa5a43c71a6f85707bb265036e86f789d61a44123b98b099bc83f842e8bdb72` |
| `telemetry_proof.py` | `e55cc2e757fa3d80fd51ea38b00e159bdf6279cb38a9320e6257a8ee8313ecb0` |
| `telemetry_records.py` | `0283fe336c5be7baf42109c53cb7387ac33f5e54ce9299122ea856555cbc4f44` |
| `telemetry_restore.py` | `f779061e66ee545e3a24b3cc31ec553cbd458d5d12813be7ab6c51af5eb03e89` |
| `telemetry_run.py` | `47e9e7ce766761c121e406f3881be22900564664f73685622c05d8b4b6083d52` |
| `telemetry_runtime.py` | `d35d9225edd3fd8e943323034bf1ad891926cac48c441ebefa5b86166a827609` |
| `telemetry_target.py` | `9766e7f30966f6c1677571ac461228d371a5394952e692a47f9c069f6f8af1f0` |
| `telemetry_transfer.py` | `b10889511e8b4a74772255426ff40443006e3a61965ab70b474f34586ecbbedb` |
| `test_tools_v4.py` | `906d64f4ab2b78e3f7e77da4197249b49a7e304fdd5dc87c25e27fec58e96ec6` |
| `upload_signed.py` | `c501de0cb00548964d879a77f739fbdd8f77a1d43af13311c5c57355b18f659f` |
| `validate.py` | `7f21d9de38ebde08d106ac86079d2e7da66dc49d6a8054f7a79b6aafc83c4298` |
