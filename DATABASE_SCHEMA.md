# Database schema
SQLite with foreign keys enabled. Tables are initialized additively by the owning modules; no destructive migration is authorized.
- resource: canonical repository name and category; version: immutable resource ID + SHA and license hint.
- account/session/login_attempt: local identity, scrypt password hashes, hashed expiring bearer sessions and persistent global throttle.
- review_event: append-only per-version decisions and evidence.
- discovery_manifest: metadata snapshot and last check per pin.
- upstream_fragment: pinned file source, sanitized output, digest, license and reviewer evidence.
- version_activation: append-only active pin decisions.
- dependency_inventory: declared root dependencies per version, not CVE results.
- discovery_job/discovery_task: bounded local queue, status, result and rate-limit retry time.
- collection_item: account-owned favorites/collections.
- project/project_history: account-owned brief and optimistic revision snapshots.
- design_system: account-owned named token presets.
- Independent exported requests.db: requests with name, item, industry, details, status and creation date; additive migration for legacy rows.
Back up with forge_backup.py. Recovery uses a separate database file, not an overwrite. Backups exclude live sessions but contain sensitive hashes and project data.

- discovery_schedule: resource-scoped interval, admin owner, enabled flag and next due time.

- vulnerability_report: pinned resource version, exact-declaration OSV report and checked timestamp.

- media_asset: owner, immutable normalized PNG bytes, digest, dimensions, name and alternative text; project briefs reference account-owned asset IDs.

- advisory_scan: pinned resource, initiating admin, immutable inventory snapshot, exact version list, partial results and resumable status.

- discovery_task adds lease_token, lease_until and retry_at with migration preserving old queued retry times.

- application_suite: private account-owned named estimate expectations, currency, validated JSON cases and optimistic revision; excluded from project exports.

- application_preset: private reusable validated estimate configurations with owner/name uniqueness and optimistic revision. No live links in exported projects.

- business_preset: account-owned authored business settings and cart configuration snapshots; revision checked; no operational order, stock or customer data.
