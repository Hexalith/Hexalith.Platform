# Story 3.6 owner package preparation

The McpCli dependency fix passed a disposable build using the exact Builds
6.13.1 package-mode build arguments and Contracts verifier. The published Folders
cohort that includes the signed creation-permission fix is still unavailable.
No owner artifact was pushed or released and no Platform package tuple was
changed or rerun.

## McpCli

The verified owner patch is committed as
`8e36c8f0e76e4504c8874cb23798c1045644b9c3` on `fix/projects-contracts-uniqueids`
in `/home/administrator/projects/hexalith/mcpcli-story-3-6-package-fix`. Its
parent is Platform's recorded McpCli gitlink,
`e0d3395afcbdcfb921853992f32fc25681ecbc6b`.
The original Platform submodule is clean and its gitlink has not changed.

The patch advances the central UniqueIds pin to 3.0.5 and keeps the dependency
policy, package-closure assertions and native fixture inputs aligned. It does
not change McpCli's standalone Projects enrollment pin or the runner's resolved
dependency mapping. The unmodified build reproduced `NU1109` with
Projects.Contracts 2.2.0. The patched Release build restored Projects.Contracts
2.2.0 and UniqueIds 3.0.5 as NuGet packages, passed the Builds Contracts verifier,
and ran `--help`. Both NuGet archives verified and the exact Projects.Contracts
archive hash matched the Platform owner lock. The ordinary owner Release solution
build, 138 focused dependency-policy and Aspire-helper tests, and two native
package-policy tests also passed.
[Restore receipt](mcpcli-restore.json)

## Folders

The source fix is already on Folders main at
`1e764c8137253f869ad38072e3d5fde7e66a1c56`, the current Platform gitlink. Five
focused Release owner tests passed for the exact command and signature binding,
metadata-only rejection without the ACL, and creation with the ACL. They were
run with package dependencies and the owner's pinned Builds 6.13.1 catalog.
[Committed owner fix](https://github.com/Hexalith/Hexalith.Folders/commit/1e764c8137253f869ad38072e3d5fde7e66a1c56)

The published Folders 2.6.0 tag points to
`9d51727270a598ce79287fdc0780231c38176733`, 24 commits before the fix. Both
repository-signed NuGet packages and both Linux/amd64 image configs report that
earlier revision. Builds 6.13.1 still selects Folders 2.5.0. A newer tag is not
a substitute for the missing fixed cohort.
[Published release](https://github.com/Hexalith/Hexalith.Folders/releases/tag/v2.6.0)

The unmodified owner source also produced local NuGet archives for Contracts and
EventStoreExtensions and Linux/amd64 container archives for Server and Workers.
The packages' repository commits and both image revision labels named the fix
commit. The disposable artifacts were not used as release inputs, loaded into
Docker, or retained. [Release and packaging receipt](folders-release.json)

The required next inputs are an owner-approved McpCli revision containing the
dependency fix, a published Folders release containing the signed permission fix
with matching packages and both images, and a published Builds catalog that
selects that Folders cohort. Only then can Platform verify and adopt the inputs
and replay both exact modes.
