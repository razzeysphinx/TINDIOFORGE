# TINDIO FORGE
Build Anything. Start Ahead.

Local-first MVP candidate. Python 3.10+; no third-party runtime dependencies.
Run `python -m unittest discover -v`.

Current capabilities: pinned repository discovery, registry and metadata, review/activation history, safe upstream HTML preview, update queue and dependency declaration inventory, account-owned collections/projects/revisions/design presets, rule-based blueprints, original motion/tokens, website assembly and independent request-inbox exports, static QA and backup.
The local HTTP API enforces authenticated identities and admin-only review. Evidence is reviewer-supplied, not independently validated.
No external code execution, paid integrations or deployment. Admins can import approved, pinned static HTML fragments with reviewed license evidence; active content and external styling are excluded.
Full F01–F05 commercial specification is not complete. This is a local MVP candidate, not a production application. See MASTER_SPEC.md, ROADMAP.md, ACCEPTANCE.md, SECURITY.md and PROJECT_HANDOFF.md.

## Local workflow
Create an administrator with `python forge_web.py --create-admin admin`, then run `python forge_web.py` and open http://127.0.0.1:8765. Save projects, preview and export ZIP files. Extract an export and run `python server.py` for local customer request intake. Requests are not confirmed bookings or paid orders.

## Container verification
`docker build -t forge-local .` builds a local test image. `docker run --rm forge-local python -m unittest discover -v` runs tests. The container server intentionally binds to its own loopback; no public ports or deployment are configured.

## Backup and recovery
`python forge_backup.py forge.db backup.db` creates a consistent, non-overwriting backup with active sessions removed. Keep backups private because they include account password hashes and project data. To test recovery, start a separate local process using `python forge_web.py --db backup.db --port 8766`; do not overwrite the original database.
