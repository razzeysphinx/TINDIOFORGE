# Local security boundary
Forge binds to loopback. Do not expose the prototype to the public network. Authenticated API uses short-lived bearer sessions, scrypt passwords and admin-only registry review. The local login throttle persists across process restarts; it is a global local throttle, not a distributed production-grade system. API rejects invalid loopback hosts, cross-origin requests, ambiguous body framing and duplicate JSON keys.
Upstream imports are limited to pinned public GitHub regular files. Verify file blob digest, pinned SPDX metadata, reviewer evidence and current version approval. Only a small HTML tag subset is rendered; attributes, CSS, external URLs and scripts are excluded. Preview frames are sandboxed. Export only permits MIT and CC0 fragments with captured license text, source reference and digest. Reviewer must verify file-specific rights and notices; metadata alone is not legal clearance. Existing independent exports are not remotely revoked.
SQLite backup creates a separate verified database and excludes active sessions.

Outstanding: comprehensive threat model, production-grade authorization, distributed throttling, dependency scanning, broader browser security tests and framework isolation. No production deployment authorized.

Dependency inventory reads pinned manifest text only. It does not resolve transitive packages, execute install scripts, or certify vulnerability absence. Update queue runs one resource per explicit local request or opted-in scheduler tick. No cloud scheduler or paid service provisioned.

Optional FORGE_GITHUB_TOKEN is read from the process environment only, sent solely to the fixed GitHub API host, never logged or persisted by Forge. CI uses its existing read-only workflow token. No redirects allowed. Rate-limited tasks remain queued until the server-provided retry time.

Static QA reports are deterministic source checks, not a security certification. Version activation requires an approved pin; revoking an active pin removes it from the current active view. Existing exports remain independent and immutable.

Local scheduler uses an explicitly authorized private process session, renews it internally only while still valid and administrator-owned, never stores the password, and stops scheduling if authorization expires or is revoked. No automatic external scheduler or cloud service is provisioned.

OSV direct exact-version scanning is explicit and admin-only. It sends declared exact package names and versions (administrators must use public dependency declarations only, not confidential names) to api.osv.dev, not repository identities or credentials; caps 100 queries and 1 MiB response; refuses partial paginated results. Non-exact declarations are reported unresolved. No transitive scan, exploitability determination or security certification. API contract: https://google.github.io/osv.dev/post-v1-querybatch/.

The multipage exported server serves only declared static routes and request endpoints; project metadata, database and Python source are not public routes. Revoked selections remain visibly retained in drafts until explicitly removed, and preview/export authorization is checked by the server. Canvas Motion Lab decodes and re-encodes bounded user images in local browser memory; no remote media upload. Offline HTML exports can contain the user's images and should be shared only if authorized. Production-grade security, privacy, license and supply-chain assessments remain open.

Explicit npm package-lock v2/v3 scanning verifies the pinned blob and inventories supported exact registry entries, including nested dependencies, without installation. CycloneDX 1.6 component inventory excludes unresolved entries and does not assert a dependency graph. New approval is blocked when a stored advisory report has known matches; existing approvals are not silently revoked. Review the manifest security status and explicitly revoke unsafe versions. OSV scope remains bounded to 100 exact versions and does not certify safety.

Local image upload requires authentication and explicit rights attestation, accepts bounded non-interlaced RGB/RGBA PNG, validates chunk CRC and decompressed scanline length, drops ancillary metadata, and stores immutable account-owned assets. Embedded PNG data URLs are the only new image source permitted in generated CSP. No external image services; backups include stored images. Rights are self-attested, not independently verified.

Live dependency inventory, static fragment import and advisory lookup now verify public repository identity. Larger OSV scans require explicit steps and preserve the prior completed report until all batches finish. Partial results do not certify safety. The approval gate uses the last completed report; manual review of partial findings is required.

Discovery worker claims are atomic under SQLite BEGIN IMMEDIATE. Expired leases recover and stale task results are discarded. Cancellation does not guarantee interrupting a current network request, but prevents late task-result publication; discovery can still record a quarantined immutable pin. No distributed production worker is deployed.

New approvals are also blocked while the latest staged scan is queued or an incomplete latest scan has advisory matches. Completed reports remain separate from partial findings; manifests surface both. Public source verification is performed before each live batch. Neither a clean result nor cancellation certifies safety.

Canvas-enabled exports include only the original Forge runtime, served by explicit local path. Static QA checks exact runtime bytes and script tag; the dashboard sandbox removes the script and retains source-image fallback. No uploaded JavaScript or upstream executable code accepted. Export CSP allows local scripts, forbids external scripts/network by default.

Separate exported operator process binds loopback and uses a startup-only password, scrypt, HttpOnly SameSite=Strict expiring in-memory sessions, CSRF token and exact origin/host checks. No public operator routes, no external scripts. Local HTTP is not production TLS, and any process with filesystem access can read the SQLite data; protect the local account and backups.

Cart prices are server-calculated from exported configuration; client cannot set prices. Variant stock transactions are atomic; contacts are unverified, stored locally for operator administration only. No payment details or marketing consent collected. Customer self-service authentication remains unimplemented; local database access must be protected.

Customer accounts use scrypt with per-account salts, random hashed in-memory session identifiers, HttpOnly SameSite=Strict cookie, exact-origin account mutations and authenticated cart submission. Orders link to the server-authenticated account ID at submission; no email-based account claims. Guest orders remain separate. No email verification/recovery, production TLS, MFA or remote customer deployment. Protect local customer data and backups.

Optional React/Vue adapters build only from validated structured generated content, use official pinned direct versions and no lifecycle scripts during CI install. Transitive versions are not pre-pinned in the source archive; actual build lockfile and MIT notice are retained in the built output. No untrusted upstream code, hydration or runtime package installation inside Forge.

Operator contact notes are local and order-administration-only, versioned with an audit record, escaped on rendering and inaccessible through customer routes. Cookie names are namespaced by local project path; sessions remain process-local. Manual privacy review and retention/deletion controls remain open.

Customer and operator HTML responses use Referrer-Policy: same-origin so legitimate same-origin browser form POSTs retain Origin; cross-origin referrers are not sent. Exact origin and CSRF enforcement are unchanged. No relaxation for opaque/null Origin.

Customer account data downloads require authenticated account identity and no-store responses; only account-owned requests and their status history are included. Account closure requires password, CSRF, same-origin and explicit confirmation; rejects pending/accepted orders, revokes sessions and detaches terminal requests. Operator contact/order records and backups remain subject to separate retention review; closure is not full data deletion.

Customer account ID allocation uses an append-only SQLite counter; closed identities are never reassigned after migration. Sessions also check persisted credential salt on authenticated requests, invalidating other local processes after password changes. No remote multi-tenant identity guarantees.

React client bundle is built only from first-party JSX and validated public item/variant data, with no secrets, external requests or arbitrary scripts. A fixed local route serves only the named bundle. No trusted business action is performed client-side; native submission and server validation remain required.

Local Forge accounts can inspect their own active session count, revoke other sessions, and change passwords with current-password reauthentication and the existing persistent throttle. Password rotation atomically revokes every account session (including private scheduler tokens), uses fresh scrypt salt, and does not change saved projects or roles. Duplicate Origin/Authorization headers are rejected. This is not public account recovery, MFA or distributed session management.

Session issuance rechecks credential salt and digest atomically during INSERT; a password rotation between verification and issuance cannot create a stale-credential session. Other-session revocation rechecks its initiating session inside a write transaction. A deterministic two-connection regression verifies the race boundary.
