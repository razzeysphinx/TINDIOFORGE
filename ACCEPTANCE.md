# Local MVP acceptance — MASTER_SPEC.md §24

**Core local MVP acceptance passed within the tested scope. Full F01–F05 commercial specification remains incomplete.** Live integrated run [48786341467](https://github.com/razzeysphinx/TINDIOFORGE/actions/runs/48786341467), browser run [48786718784](https://github.com/razzeysphinx/TINDIOFORGE/actions/runs/48786718784), and registry/Docker results listed in PROGRESS.md establish the initial workflow. Later additions are independently verified in PROGRESS.md.

| # | Required capability | Observed evidence / scope |
|---|---|---|
| 1 | Register real GitHub repository | Live public MDN repository registration |
| 2 | Retrieve legitimate metadata | Real GitHub API response |
| 3 | Classify and record license | Pinned CC0 license text and metadata; reviewer evidence required |
| 4 | Detect duplicates | Repeated registration idempotent |
| 5 | Review and approve | Explicit admin review in disposable acceptance database |
| 6 | Store approved version | Historical commit and activation retained |
| 7 | Searchable library | Authenticated registry search and dashboard |
| 8 | Isolated approved preview | Real pinned HTML imported, restricted tag subset, sandboxed iframe; no executable source |
| 9 | Business requirements | Validated form and persisted project brief |
| 10 | Industry blueprint | Deterministic rules across twelve profiles |
| 11 | Compatible templates/components | Three original layouts, approved category/license matches; not a general dependency solver |
| 12 | Original DESIGN.md | Generated from project configuration |
| 13 | Assemble resources | Approved CC0 fragment and first-party components in exported source |
| 14 | Functional business module | Persistent independent request intake and manual acceptance, optional atomic capacity/stock constraints |
| 15 | Render website | Generated preview and extracted website HTTP servers |
| 16 | Desktop/mobile behavior | Actual Chromium 1280/390 px viewport checks |
| 17 | Accessibility and functional checks | Automated axe WCAG-rule checks, keyboard, static QA and business HTTP tests; manual review remains |
| 18 | Independent runnable source | ZIP extracted and served as three standalone Python applications |
| 19 | Detect upstream update | Real distinct MDN current commit discovered |
| 20 | Preserve approved version | Older approved/active pin remained selected while update quarantined |

All three initial businesses passed end-to-end request intake/acceptance. Expanded automated axe run 48788352446 found zero violations in 16 generated-site and dashboard cases; two incomplete workspace rules per viewport prompted semantic viewport-group and empty-table corrections. Manual assessment remains required; verify follow-up CI. No formal WCAG conformance, exhaustive dependency audit, production authorization/security review, load testing or real payment/booking deployment is asserted. Expanded Canvas effects export independently; do not equate them with complete production WebGL/video/3D adapters.

## Historical checkpoints
Baseline 5a10785: registry CI 48727162530, browser 48727162478, Docker 48727162604 passed.
Criteria 1–4, 19–20: metadata adapter and dedup/update fixtures implemented; live discovery pending verification.
Criteria 5–7: authenticated review, pinned registry, searchable library verified by integration tests.
Criterion 8: original sample preview verified at baseline; pinned upstream static import/preview added, live import not yet verified.
Criteria 9–12: industry brief and configurable sections, original DESIGN.md; automated component recommendations not complete.
Criterion 13: selection and assembly of reviewed MIT/CC0 fragments now implemented, tests pending.
Criteria 14–18: independent request intake, ZIP export, desktop/mobile browser smoke, three standalone HTTP acceptance tests and semantic checks passed at baseline. Full accessibility audit remains incomplete.
Do not declare MVP complete until live upstream import and assembly, live discovery and accessibility/security checks are verified. Advanced motion, media, billing and production infrastructure deferred in BACKLOG.md.

6e99bcd: registry, browser, Docker and live discovery workflows passed. Live public metadata acceptance established. Pinned CC0 live import and three-industry assembly workflow added, awaiting execution.

63ce91a: live pinned CC0 import, preview and three assembled exports passed; registry CI passed. Added rule-based industry recommendations, standalone browser keyboard/viewport checks and backup/recovery tests; newest CI pending.

Functional module expanded to industry-specific validated request intake and manual operator review. HTTP acceptance exercises persistence and status updates for all three industries. Latest verification pending.

bc73314 passed registry, browser, Docker and live discovery after rate-limit correction. Design systems, tokens and original reduced-motion CSS passed prior CI. New version manifests/rollback and per-project static QA added; awaiting CI.

Current functional baseline 8cc4214 passed registry, browser and Docker. OSV exact-version live lookup passed on 72a5dfb. Expanded twelve industries, first-party components/templates, motion studies, builder, scheduler and optional business constraints. Added live end-to-end acceptance covering all core registry/generation/update/independent export operations in one real HTTP session, with previous pinned MDN commit verified against current branch. Awaiting live CI before release-candidate decision.


## Current verified extensions (2026-12-12)
466984c passed all three main workflows: sixteen industry profiles with original starter recipes and 48 authored-page guides; added five reference-only pinned form/keyboard records and static form QA. ba7d919 passed all three main workflows for local operator contact history; d11a14f passed registry, Docker, browser and live discovery for batch block properties and dependency graph coverage reporting. These extend tested local scope, not commercial acceptance. See PROGRESS.md for new runs awaiting completion.
