# TINDIO FORGE
Build Anything. Start Ahead.

Local-first MVP with verified core acceptance. Python 3.10+; no third-party runtime dependencies. Full commercial F01–F05 remains under development.

## Quick start
1. Clone this repository and open its directory.
2. Run `python forge_web.py --create-admin admin` and choose a strong local password.
3. Run `python forge_web.py` and open http://127.0.0.1:8765.
4. Sign in, register reviewed resources or use the original component library, create a project, preview it and export its ZIP.
5. Extract into a new folder and run `python server.py --port 8000` for a standalone local website. Use `python server.py --list-requests` to inspect customer requests. Accept or decline them through `--set-status ID accepted` or `declined`.

## Implemented
Pinned public GitHub discovery, searchable registry, review and activation history, quarantined update queue, recoverable task leases and opt-in local scheduler; pinned npm v2/v3 and Pipfile.lock inventory, inferred npm dependency relationships, CycloneDX SBOM and resumable OSV reports with stale-scan protection. Twelve industry profiles, six layouts, four reusable request modules and twelve original configurable components. Deterministic brief planning with explicit review/apply, editable sections, unified responsive block ordering, up to six additional pages, revisions, tokens, DESIGN.md and independent ZIP exports with dependency/hash/attribution manifests. Optional shared and provider-specific interval capacity and stock constraints are enforced on manual acceptance, with operating hours, provider schedules, date exceptions, transactional rescheduling, cancellation, fulfillment and status history. Account-owned local media supports four embedded image effects. Ten CSS motion studies and ten interactive Canvas modes can be included in generated sites; the sandbox preview retains static source-image fallbacks. the separate Canvas Motion Lab at /motion-lab provides ten image-powered modes, local uploads, PNG export and self-contained offline HTML.

Runtime is loopback-only. No automatic approval, arbitrary upstream execution, paid integration or production deployment. Existing GitHub Actions usage is not a verified zero-cost guarantee. For scope and evidence see ACCEPTANCE.md, PROGRESS.md, ROADMAP.md, SECURITY.md and PROJECT_HANDOFF.md.

## Tests and local operation
Run `python -m unittest discover -v`. Browser, live and Docker commands are in TESTING.md. For explicit scheduled discovery while the local server is running, use `python forge_web.py --scheduler-admin admin`; this prompts for the existing admin password. Configure schedules in the dashboard.

`docker build -t forge-local .` and `docker run --rm forge-local python -m unittest discover -v` exercise the local image. No public port configuration is supplied.

## Backup and recovery
`python forge_backup.py forge.db backup.db` creates a consistent, non-overwriting backup with active sessions removed. Keep backups private because they include account password hashes and project data. Test a separate local recovery process using `python forge_web.py --db backup.db --port 8766`; do not overwrite the original.

### Local operator dashboard
In an extracted site, run `python server.py --operator --port 8001` separately from the customer server. Choose a temporary strong operator password at startup; open http://127.0.0.1:8001. Review requests, accept/decline/cancel/fulfill, reschedule and adjust stock. This is a local single-operator service, not a production authentication system. It never exposes operator routes on the customer website server.
