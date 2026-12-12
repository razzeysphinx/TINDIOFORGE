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
Pinned public GitHub discovery, searchable registry, review and activation history, quarantined update queue, recoverable task leases and opt-in local scheduler; pinned npm v2/v3, Pipfile.lock, Cargo.lock and declared NuGet packages.lock.json inventory (Cargo parsing requires Python 3.11+), inferred npm and unambiguous public Cargo dependency relationships, CycloneDX SBOM and resumable OSV reports with stale-scan protection. Sixteen industry profiles and starter packs, sixty layout templates, four reusable request modules and 120 original configurable component entries. Searchable file-level research catalog (twenty-one pinned MDN examples, one import candidate; no automatic approval). Deterministic brief planning with explicit review/apply, editable sections, eight-level nested responsive block groups, visual layout map, unified content/layout undo/redo, per-breakpoint widths and typography controls, up to six additional pages, revisions, tokens, DESIGN.md and independent ZIP exports with dependency/hash/attribution manifests. Optional shared and provider-specific interval capacity and stock constraints are enforced on manual acceptance, with operating hours, provider schedules, date exceptions, transactional rescheduling, cancellation, fulfillment and status history. Account-owned local media supports four embedded image effects. Ten CSS motion studies and ten interactive Canvas modes can be included in generated sites; the sandbox preview retains static source-image fallbacks. The separate Canvas Motion Lab at /motion-lab provides ten image-powered modes, local uploads, PNG export and self-contained offline HTML.

Runtime is loopback-only. No automatic approval, arbitrary upstream execution, paid integration or production deployment. Existing GitHub Actions usage is not a verified zero-cost guarantee. For scope and evidence see ACCEPTANCE.md, PROGRESS.md, ROADMAP.md, SECURITY.md and PROJECT_HANDOFF.md.

## Tests and local operation
Run `python -m unittest discover -v`. Browser, live and Docker commands are in TESTING.md. For explicit scheduled discovery while the local server is running, use `python forge_web.py --scheduler-admin admin`; this prompts for the existing admin password. Configure schedules in the dashboard.

`docker build -t forge-local .` and `docker run --rm forge-local python -m unittest discover -v` exercise the local image. No public port configuration is supplied.

## Backup and recovery
`python forge_backup.py forge.db backup.db` creates a consistent, non-overwriting backup with active sessions removed. Keep backups private because they include account password hashes and project data. Test a separate local recovery process using `python forge_web.py --db backup.db --port 8766`; do not overwrite the original.

### Local operator dashboard
In an extracted site, run `python server.py --operator --port 8001` separately from the customer server. Choose a temporary strong operator password at startup; open http://127.0.0.1:8001. Review actual request status counts, filter and page inbox results, accept/decline/cancel/fulfill, reschedule and adjust stock. Variant stock history records successful allocations, releases and manual adjustments. This is a local single-operator service, not a production authentication system. It never exposes operator routes on the customer website server.

### Optional framework source export
Choose static React, static Vue, interactive React, interactive Vue, Tailwind or Next.js in the dashboard and export. The original HTML/Python export remains available without Node. The ZIP contains the independently runnable static/Python site plus a separate `framework/` folder with structured page source, pinned direct build dependencies and MIT notice. To rebuild explicitly, enter `framework/`, run `npm install --ignore-scripts`, inspect the generated lockfile and audit, then `npm run build`. Run `python server.py` from the resulting `framework-site/` directory. Static React/Vue render static markup; interactive React/Vue add local bundled catalog search and cart estimates with native form fallback and server-authoritative totals. Client bundles exclude inventory stock and hidden catalog item names. Tailwind compiles a bounded utility layer alongside the original CSS, and Next.js builds static pages and retains rendered markup without Next bootstrap scripts. No hydration or complete utility-class conversion. No package installation inside Forge. The built output preserves the lockfile and source notice; `QUALITY.json` refers to the original static source.

### Local commerce and customer accounts
For retail projects, configure the optional cart JSON with currency, product variants, unique SKUs, minor-unit prices and initial stock; leave legacy stock blank. Customers can submit multiple variants as guest requests or create local accounts to view their own subsequent orders. Customers can change passwords (revokes all active account sessions) and cancel their own pending requests; itemized order history is private. Operators manually accept/cancel/fulfill, adjust variant inventory and record local contact labels/notes. No payment, shipping/tax computation, email verification or production identity service. Guest orders cannot be claimed by email. Treat exported requests.db and backups as private data.

### Builder additions
Duplicate a saved project into a separate owner-scoped project with fresh revision history, or archive and restore its saved revision without deleting history/assets. Save reusable components in your private library and copy them to either editor; changes/removal do not modify copies. The bounded eight-level layout groups support parent widths, preserve full-width request forms, and work with earlier layout plans. Secondary pages have visual component editing, responsive block ordering and nested layout controls, optional advanced JSON, navigation labels, visibility, ordering and meta descriptions. Start without default sections, or inspect generated files in the authenticated read-only source inspector. No arbitrary custom code execution.

### Customer data controls
Authenticated local retail customers can download their own submitted account/order data as JSON and close their account with password, CSRF and explicit confirmation after active requests are resolved. Closure deletes credentials and detaches terminal orders; operator records, contact information and backups remain. This is not complete personal-data erasure. Persisted credential epochs invalidate sessions across local server processes after password rotation, and account IDs are never reused after migration.

### Verify an exported archive
From the Forge repository, run `python forge_verify.py path/to/export.zip` before extracting an original static or optional framework source ZIP. It checks safe ordinary file paths, bounded archive sizes, exact manifest membership and SHA-256 checksums without executing or extracting contents. A matching unsigned manifest is not proof of trusted provenance or code safety.

### Responsive preview and placement
Device previews have exact 390, 768 and 1280 CSS-pixel viewports; on a narrow dashboard, scroll within the preview region. Home and secondary-page editors support per-breakpoint grid-column starts bounded to a 12-column parent, preserving full-width request forms. This remains structured grid editing rather than arbitrary absolute placement.

### Declarative estimate applications
Enable the quantity-estimate module in the builder. Set base unit prices, optional all-units quantity tiers, and up to four independently eligible fixed/per-unit add-ons. Visual editors synchronize with the text/JSON configuration; explicitly apply each draft change, validate settings and use the authenticated rule tester before saving/exporting. The highest qualifying tier determines the price of every unit. Estimates are read-only, use integer minor units, and do not store submissions, accept payment, or reserve stock. Native forms work without JavaScript; React/Vue/Next-client exports additionally disable ineligible options and show itemized server results. This is a bounded declarative calculator, not a general workflow or arbitrary code engine.
