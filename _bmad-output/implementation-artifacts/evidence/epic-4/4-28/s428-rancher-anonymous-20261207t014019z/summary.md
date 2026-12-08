# Story 4.28 signed anonymous Rancher access from the allowlisted workstation

**Both protected routes denied credential-free requests.** From the allowlisted operator workstation, the capture verified the pinned private CA and Rancher hostname, with no cookies, credentials, DNS queries or redirects. The three read-only requests ran within the signed window and no mutation took place. All encrypted receipts were independently read back and checked against the exact decision, permitted path order, request times and response hashes. [Sanitized result](result.json)

| Surface | Observed outcome |
| --- | --- |
| Rancher clusters API | HTTP 401 without credentials |
| Rancher proxy to the imported workload cluster | HTTP 403 without credentials |
| Rancher UI root | HTTP 200 on the private route. No authentication or authorized browser access was tested. |

The signed workstation decision is spent. Since the workstation is on an allowed path, this proves anonymous API and proxy refusal there, not a network denial. The public and private non-allowlisted vantages, Administrator browser and MFA, authenticated unentitled principals, preservation, and a running fenced restore remain independently scoped. Story 4.28, staging and G1 are unchanged.
