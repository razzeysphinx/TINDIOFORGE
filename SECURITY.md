# Local security boundary
Forge binds to loopback. Do not expose the prototype to the public network. Authenticated API uses short-lived bearer sessions, scrypt passwords and admin-only registry review. The local login throttle persists across process restarts; it is a global local throttle, not a distributed production-grade system. API rejects invalid loopback hosts, cross-origin requests, ambiguous body framing and duplicate JSON keys.
Upstream imports are limited to pinned public GitHub regular files. Verify file blob digest, pinned SPDX metadata, reviewer evidence and current version approval. Only a small HTML tag subset is rendered; attributes, CSS, external URLs and scripts are excluded. Preview frames are sandboxed. Export only permits MIT and CC0 fragments with captured license text, source reference and digest. Reviewer must verify file-specific rights and notices; metadata alone is not legal clearance. Existing independent exports are not remotely revoked.
SQLite backup creates a separate verified database and excludes active sessions.\n\nOutstanding: comprehensive threat model, production-grade authorization, distributed throttling, dependency scanning, broader browser security tests and framework isolation. No production deployment authorized.

Dependency inventory reads pinned manifest text only. It does not resolve transitive packages, execute install scripts, or certify vulnerability absence. Update queue runs one resource per explicit local request, with no scheduled external spending.

Optional FORGE_GITHUB_TOKEN is read from the process environment only, sent solely to the fixed GitHub API host, never logged or persisted by Forge. CI uses its existing read-only workflow token. No redirects allowed. Rate-limited tasks remain queued until the server-provided retry time.

Static QA reports are deterministic source checks, not a security certification. Version activation requires an approved pin; revoking an active pin removes it from the current active view. Existing exports remain independent and immutable.

Local scheduler uses an explicitly authorized private process session, renews it internally only while still valid and administrator-owned, never stores the password, and stops scheduling if authorization expires or is revoked. No automatic external scheduler or cloud service is provisioned.

OSV direct exact-version scanning is explicit and admin-only. It sends only public package names and versions to api.osv.dev, not repository identities or credentials; caps 100 queries and 1 MiB response; refuses partial paginated results. Non-exact declarations are reported unresolved. No transitive scan, exploitability determination or security certification. API contract: https://google.github.io/osv.dev/post-v1-querybatch/.
