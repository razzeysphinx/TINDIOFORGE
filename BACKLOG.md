# MVP-first backlog
Deferred: exhaustive F01 research, large component catalog, advanced motion/3D, AI/media adapters, billing, multi-tenancy, PostgreSQL, cloud deployment, advanced drag-and-drop.
Required before MVP acceptance: real GitHub metadata and update detection, independently verified licensing, isolated approved component preview, dashboard collections, configurable business modules, browser/mobile/accessibility tests, secure local API and independent exports.
Current batch: original static website export CLI for three industries. Not a complete business backend. No third-party imports, paid services or production deployment.
Next: authenticated generator UI, persistent project editing, booking/order persistence, discovery and browser verification.

## Integration checkpoint
Implemented: authenticated project persistence, revision conflict checks, GitHub discovery adapter, dashboard collections, standalone SQLite request intake. Previous project CI passed. Latest batch adds HTTP lifecycle coverage and local login throttling. Remaining: browser execution, approved component previews, live discovery, full license evidence, accessibility, stronger production-grade security. Local-only architecture remains intentional.

Browser CI initially failed before executing tests because ubuntu-latest moved to Ubuntu 26.04, unsupported by the pinned Playwright version. Pin Ubuntu 24.04 and isolate Python dependencies. Docker smoke workflow added; both require verification. No production deployment.

Verified all three CI workflows on e72b440: registry 48721988139, browser 48721988124, Docker 48721988208. Project history and restoration API added; UI and CI verification pending. Preexisting projects retain their current revision as the earliest available snapshot.

Approval-gated original static component samples added. Actual upstream component rendering remains outstanding; no third-party code execution is enabled. Revision dashboard registry and Docker CI passed; browser verification pending at time of change.

All three CI pipelines passed on 78f0132. Basic section ordering and visibility controls implemented; browser regression coverage for these controls pending. Actual upstream rendering, live discovery, comprehensive accessibility and acceptance audit remain outstanding.

Added independent exported-site HTTP acceptance tests for restaurant, clinic and retail, configurable local export port, browser section visibility/reorder regression, and logout history clearing. Tests await CI. These exercise request intake, not full booking or commerce.

Commit 2e68867 passed registry, browser and Docker CI. Added opt-in live GitHub discovery workflow and semantic accessibility checks. Full accessibility conformance and actual upstream rendering remain unverified.

5a10785: registry, browser and Docker CI passed. Added approved pinned static HTML import, Git blob integrity checks, pinned license fetch, file review evidence, revocation-gated preview, dashboard and adversarial tests. Live discovery workflow now runs on relevant pushes. Actual live HTML import and richer CSS/framework rendering still require verification. No third-party code execution.

Added component selection and assembly into independent website exports, version approval checks at generation time, MIT/CC0 attribution manifests and full license text in ZIPs. Other licenses preview-only pending export review. Acceptance/security documentation added. Live import and latest CI pending.

6e99bcd: all four CI checks passed, including live public discovery. Added narrowly scoped HTML body extraction and pinned CC0 fixture verified by source inspection (mdn/learning-area, 21973263ba859ff3477919087b488157f9d618a6); live test runs in disposable database and checks independent assembly for all three industries. Awaiting latest CI.

Added deterministic blueprint recommendations, browser keyboard/viewport checks for each generated industry, consistent SQLite backups excluding live sessions, and backup restoration tests. Full WCAG audit, rich framework rendering, production security and optional features remain outstanding.

Domain-specific request fields and operator inbox added: restaurant date/time/party size, clinic date/time, retail quantity; persistent pending/accepted/declined status and local CLI review. No automatic availability, payments, inventory or clinical records. CI pending.

7b04808 registry and Docker passed; browser standalone check failed because the wrapping select label included option text. Added an explicit accessible name and native date/time keyboard-stop handling. Reverification required.

Added persistent local login throttling, expired-session cleanup, strict loopback Host/Origin validation, duplicate JSON/framing checks and browser lifecycle of a synthetic approved component through preview, recommended assembly and downloadable ZIP. Latest CI pending.

Added persisted discovery metadata, category/license search, bounded resumable admin refresh jobs, cancellation, and pinned package.json/requirements.txt dependency declaration inventory. No automatic scheduler or vulnerability scanner; those remain open. CI pending.

Added reusable account-owned design systems, validated tokens, tokens.json and DESIGN.md exports, and three original CSS motion choices with reduced-motion safeguards. Dashboard and browser tests updated. Advanced motion playground/framework components remain deferred.

Live c4e8d43 discovery failed with public GitHub HTTP 403 rate limit; registry/browser/Docker passed. CI now uses the existing read-only workflow token and jobs persist rate-limit retry times. Reverify actual live requests. No personal token required.

Added static generated-site quality reports (explicit unrun checks), dashboard QA, version manifests and explicit approved-version activation/rollback with history. Activation is advisory selection metadata; individual exports remain pinned by fragment ID. Latest CI pending.

Consolidated exact 2477-line master specification, architecture and schema, pinned source audit, license policy, roadmap, deployment/operating costs and testing/handoff documentation. Deep exhaustive research and advanced commercial scope remain open; do not declare full phase completion.

Opt-in local scheduled discovery added. One task per minute, persistent schedules, admin-only configuration, no automatic scheduling unless explicitly enabled at server startup. Session expires after one hour; scheduler pauses instead of retaining credentials. Production daemon/leases remain deferred.

Expanded shared taxonomy to 12 profiles using four reusable request modules. Three first-party templates, editable business information, About and FAQ sections, template selection and persistence. Industry names and fields served from one profile contract shared by exported server. All-profile generation tests and dashboard regression added. Not full business-specific booking/inventory/payment functionality.

Implemented all ten mandatory effect names as original lightweight CSS/geometric studies, interactive playground, configuration/source inspection, project inclusion and export. Advanced shader, photographic media upload, true pointer-tracked parallax, WebGL and production-quality implementations remain open; do not mark full advanced effects complete. Browser and unit verification added.

Added first-party configurable component catalog (feature grid, process steps, price list, contact details), escaped text property editing, previews, reorder/removal and independent export. Section drag/drop, keyboard fallback, viewport controls and opt-in debounced live preview. Scheduler now renews only the explicitly authorized private local process session while account remains admin. No public token-renewal API. CI pending.

Added bounded OSV exact direct dependency advisory lookup, persisted reports, explicit dashboard action, unresolved range reporting and live API smoke test. Transitive lockfile resolution, additional ecosystems, vulnerability severity and policy integration remain outstanding. No paid API or package execution.

Added opt-in local shared slot capacity and stock constraints, atomic accept/status transitions and inventory decrement, restocking CLI and accepted-request calendar. Dashboard config persists in revisions and exports. Browser acceptance now covers first-party component and motion integration into exported ZIP. No checkout, automatic customer confirmation, duration overlap, per-provider calendars or payments.

Added idempotent quarantined seed of six audited reference pins and full live HTTP acceptance harness, including actual distinct historical/current GitHub commits, preserved approval/active pin, live fragment import, recommendation, preview/static QA and three independent extracted business servers with real request intake/operator acceptance. Live workflow pending. No auto-approval of user's library.

Live ce3e2b9 end-to-end acceptance passed (48786341467), registry/Docker passed. Added dashboard navigation and skip link, stronger computed visual-state/reduced-motion tests, motion contrast adaptation, scoped intensity controls, and test-only pinned axe-core 4.14.1 WCAG checks across six generated views and four login/workspace views. Automated accessibility is not full WCAG conformance; browser CI pending.

Added local image-powered Canvas Motion Lab with ten original rendered modes, bounded upload decode, duration/intensity/progress, pointer parallax, reduced motion, still PNG and self-contained offline HTML export. Browser tests compare rendered pixels and reopen actual exported HTML offline. Uploaded images remain browser-memory-only; lab exports are independent, not yet automatically embedded in generated website projects. Production shaders/video, richer media management and 3D models remain open.

Added multipage static projects (up to six authored pages), validated slugs, real navigation in standalone exports, page editing and preview picker, all-page static QA and exported-server path allowlist. Motion Lab avoids per-frame image canvas allocations and supports re-exporting offline HTML. Browser and unit checks pending.

## Current priorities (supersede historical pending notes above)
Core MVP acceptance passed live (ce3e2b9); axe checks passed (07b4ff2) with manual workspace review outstanding. Canvas Motion Lab and multipage builder green (f6dfda0, fbc571a). Preserve approved pins and existing project drafts. Further scope: audited curated components/templates, actual dependency compatibility and isolated framework adapters; complete pinned lockfile/SBOM/advisory policy; durable worker coordination; time-duration/provider booking constraints, order/fulfillment modules without payments; integrated image-powered effects, advanced media/3D/shader and professional canvas; manual WCAG/cross-browser, threat modeling and production load/security review. No paid integration or deployment. See ROADMAP.md and PROGRESS.md for current evidence.

Added npm v2/v3 pinned lockfile inventory, CycloneDX component export, OSV nested dependency inclusion and advisory-aware new review gate. Other package managers, large-lockfile pagination, dependency graph and automated revocation remain open. CI pending.

Expanded booking capacity to overlapping intervals with persisted accepted interval snapshots, optional per-service durations, transactional cancellation/fulfillment and recorded stock restoration, append-only status history. Legacy accepted retail rows lacking allocations cannot be cancelled automatically. No payment, notification or provider-specific calendar. CI pending.

Expanded first-party library to 12 configurable components and six layouts; static-target compatibility report with active pin and upstream advisory context, advisory-aware recommendations, and actual runtime/file hash/third-party notices manifest in every generated export. Framework conversion/execution remains unsupported. CI pending.

Added explicit account-owned local PNG media storage (20 assets per account), bounded decoding, metadata stripping, rights attestation, image reveal/comparison/accordion/pair effects integrated into saved projects and independent exports. No external image uploads or arbitrary executable imports. Full Canvas Lab effect embedding and asset deletion/migration remain outstanding. CI pending.

Media follow-up: invalid PNG compression returns validation error; explicit deletion for unused account assets, with saved/history references protected. Browser independently serves extracted media-bearing export under actual CSP. Added real public pinned npm v3 lockfile/SBOM CI fixture (MDN express tutorial, 52c8a3d). No source install. CI pending.

Added resumable advisory scan jobs up to 2,000 exact versions, 100 per explicit step, cancellation and atomic report publication with inventory fingerprints; failed requests retain cursor and prior completed report. Public repository identity checks now precede live inventory/import and OSV calls. No auto-running external scans. CI pending.

Discovery queue now uses SQLite atomic lease claims, 120-second lease recovery, persisted retry timestamps, stale-result suppression and cancellation of queued/in-flight tasks. Scheduler selects eligible jobs instead of starving behind rate-wait jobs. Cancellation cannot undo a network operation already in progress; any late discovered version stays quarantined and cannot overwrite the cancelled task result. Multi-connection regression coverage; production worker coordination and hard total network deadlines remain open.

Appointment profiles now support explicit provider selection, per-provider eligible services and capacity alongside shared duration-aware capacity, with conservative legacy unassigned-booking accounting. Independent HTTP export test includes configured clinic provider. Operating hours, appointment reminders and payment integration remain open. CI pending.

Advisory scan commits now recheck inventory and cursor inside SQLite write transaction; approval blocks while latest scan queued and when cancelled/stale scan has known findings. Version manifest exposes partial scan progress. Live lockfile fixture now exercises full staged OSV scan of over 100 public package versions. CI pending.

Unified responsive block layout added: enabled sections, first-party components, approved static imports and image/motion effects can be ordered together with full/half/third widths; request forms remain full width; mobile stacks. Layout persists in revisions, previews and independent exports, with strict exact-key validation and no arbitrary HTML/CSS input. Full freeform absolute-position visual canvas remains open. CI pending.

Added deterministic natural-language brief planner with explicit structured fields, industry ambiguity handling, requested-feature limitations, style token/layout recommendations, authenticated API and explicit review/apply action. Source framework hints from pinned npm declarations are shown in static compatibility reports; no React/Vue/Svelte conversion or execution. Tests pending.

## Latest remaining scope (supersedes earlier pending notes)
See PROGRESS.md for observed successful runs and the unified-layout browser regression/fix. Prioritize additional audited components and framework isolation, lockfile ecosystems/dependency graph, operating hours and richer commerce/customer workflows, full Canvas Lab effect embedding, professional freeform canvas, manual accessibility/cross-browser/security/load reviews. Existing local functionality must remain intact. No paid or production integration.

Booking operating hours, date exceptions, provider weekly availability and booking interval grid now validate intake and acceptance. Operator rescheduling is transactional with prior allocation excluded and immutable change history; rejected changes preserve the old booking. Configuration uses local wall-clock times and explicit JSON. CI pending.

Added npm installed-path dependency graph with unresolved edges and CycloneDX relationships, plus Pipfile.lock spec 6 public-PyPI exact-version inventory/SBOM/OSV integration. Graph edges are inferred from declarations and installed paths; no semver verification or Python graph. Unsupported sources excluded. CI pending.

Review gate now checks inventory fingerprint freshness atomically with approval. Existing approvals remain unchanged; stale reports are labeled and omitted from new recommendations, and short advisory scans recheck inventory before publication. CI pending.

Added ten original Canvas Lab drawing modes as website-integrated first-party runtime with explicit account-owned image selection, persisted controls and responsive canvas block. Sandbox preview remains static; independently served exports execute only the local renderer. Full advanced WebGL/video remains deferred. CI pending.

Independent exported sites now include a separate loopback operator dashboard with temporary password authentication, expiring sessions, CSRF/origin validation, request status history, rescheduling and stock adjustments. No customer administration routes on public intake server. Production identity/RBAC, TLS and remote deployment remain deferred. CI pending.

## Current remaining scope
All ten original Canvas modes now run in independent website exports; Docker packaging fixed and tested. Operating hours/rescheduling and npm/Pipfile inventory passed. Remaining deeper source audits, framework adapters, additional ecosystems and full graph, full commerce/customer identity, professional canvas, advanced WebGL/video, manual accessibility/cross-browser/security/load review. Local operator authentication is not production RBAC/TLS. No paid or deployment integrations.

Added one-level nested responsive groups, per-block desktop/tablet/mobile widths, padding, alignment and panel properties, eight original components (20 total) and four layout templates (10 total). Existing flat layout plans remain valid. CI pending; arbitrary freeform positioning remains deferred.

Added opt-in React 19.3.1 and Vue 3.5.47 static SSR source exports with inspected upstream MIT notices, bounded structured HTML tree conversion, isolated build folders, no hydration and existing independent Python business runtime. No dependency installation inside Forge; browser CI builds official dependencies with scripts disabled. Next.js/Tailwind/client framework editing remain open; transitive lockfiles generated only at explicit install. CI pending.

Added retail multi-item cart requests, explicit variant SKUs/prices in minor units, transactionally allocated variant stock, cancellation/fulfillment, immutable submitted prices, status history and local operator customer contact directory. Cart and legacy stock modes are mutually exclusive. No payment, tax/shipping, customer authentication or marketing. CI pending.

Added optional local customer registration/login and account-owned cart history to retail exports. Guest and old orders cannot be claimed by email; unverified contact directory remains operator-only. Separate in-memory customer sessions, exact-origin authenticated cart submission and logout CSRF. No password recovery, email verification or remote access. Independent HTTP isolation test pending CI.

Added 12 original industry starter recipes with layout/design/section presets, real-data prompts and suggested components (no invented facts); searchable three-file pinned MDN research catalog with one explicit registration candidate and two reference-only records. No upstream automatic approval or import. CI pending.

Builder now has a schematic selectable/drag-reorder visual map with desktop/tablet/mobile widths, layout-only undo/redo (30 snapshots), property focus preservation, component index remapping on deletion/reorder, and original typography/width design tokens. Draft structural changes reset layout undo history; no freeform pixel canvas. Browser regression tests pending.

Framework builds now verify installed direct package versions against the lockfile, preserve build lockfile and MIT notice in the independently runnable output, and recompute actual output file hashes. Browser CI exercises a Vue cart/customer account and React booking, plus an independent Chromium customer-to-operator cart allocation/cancellation lifecycle. CI pending.

Added local operator contact labels and notes with revision conflicts and change audit, protected from customer views; per-site cookie names prevent same-host local sites from overwriting each other's sessions. Serialized cart schema initialization across local processes. Added focused Firefox and WebKit smoke for 390/768/1280 responsive nested layouts and actual request submission. CI pending.

Browser 48800985044 exposed a framework-built customer registration failure despite successful HTTP integration. Use same-origin referrer policy (not no-referrer, which can make browser form POST Origin opaque), retaining strict origin checks; correct HTML username pattern escaping. Added observed form POST status and Origin assertions for both customer and operator. Reverification pending.

Live file-level audit smoke verifies all three pinned MDN source blobs and CC0 license, then explicitly reviews/imports the single eligible candidate in a disposable test database and assembles it with attribution. No real library approval or import. Existing live acceptance suite reruns on this change.

## Current priorities (supersede prior historical pending notes)
See PROGRESS.md for verified/pending results. Continue deeper licensed source/template research, full framework/client adapters (Next.js/Tailwind not implemented), freeform deeper-nested editor, customer privacy/retention/recovery and richer order workflows, additional lockfile ecosystems and complete graphs, advanced shaders/video/3D, comprehensive manual WCAG/security/load reviews. No payments, deployment or paid services authorized. Local identities are not production-grade.

Project duplication now copies the selected saved revision into a new owner-scoped project, validates current permissions/assets, and creates independent revision history. Unsaved draft changes are deliberately not copied. CI pending.

Added two-level responsive grouping with validated outer/inner widths and full-width request ancestors. Existing flat and one-level layouts remain compatible. Browser tests exercise nested groups, saved project copies and source preservation. CI pending.

Optional Tailwind 4.1.18 export adds a real isolated compiled utility layer to original CSS, with explicit static class selection and MIT notice. Existing Python runtime retained; not a full utility conversion. Browser build verification pending.

Secondary pages now support independently validated original components and responsive block layouts, custom navigation labels/visibility/order and escaped metadata. Old three-field pages remain valid. Page component/layout configuration uses structured JSON rather than full visual page editing. CI pending.

Added empty default-section selection for blank-start projects (preserves custom components/pages), and read-only authenticated generated source listing/inspection with 1 MiB per-file cap, exact generated path allowlist and text-only DOM rendering. CI pending.

Customer portal: itemized order history, owner-only pending cart cancellation with atomic status audit, password change requiring current credential and CSRF with all account sessions revoked. Accepted orders remain operator-controlled. No password recovery or email verification. CI pending.

Blank-start changed an old test contract: empty section lists are intentionally valid, unknown and duplicate values still fail. Added source inspector HTTP authorization/path boundary regression checks and scoped pending-status browser assertion. Reverify CI.

Optional Next.js 16.5.1 static export builds original validated structured page trees using official Next/React packages, then extracts marked server-rendered page markup into the independent Python business site. Retains Next/React MIT notices and actual build lockfile. No Next bootstrap scripts, server runtime or hydration are shipped; client-side Next editing remains deferred. CI pending.

## Latest remaining scope
Tailwind and Next.js static build adapters implemented (no hydration/full client editing); deeper responsive group editor, secondary-page structured layout, source inspection and project duplication implemented. Customer password rotation/pending cancellation implemented. Continue full visual secondary-page editing, deeper/freeform layout, interactive client-side framework adapters, larger vetted template catalog, privacy lifecycle, additional dependency ecosystems, advanced motion and production-grade review. See PROGRESS.md for observed verification.

Secondary pages now have component CRUD, responsive visual block map, per-breakpoint widths, nested groups and layout undo/redo, with advanced JSON preserved for compatibility. Browser regression tests use visual controls. CI pending.

Expanded first-party catalog to 32 configurable components (five new semantic render patterns) and 14 original layouts. No upstream content copied or invented business claims. Automated generator/QA tests added; CI pending.

Fixed mobile disclosure touch target flagged by axe, guarded concurrent visual component additions. Added authenticated owner-only JSON account data export and password-confirmed account closure, blocked while active orders remain. Closure removes credentials and detaches terminal orders but preserves business/contact records; not full data erasure. Tests pending.

Cargo.lock v3/v4 support added for public crates.io exact versions, SBOM purls, OSV scopes and stale report fingerprint. Workspace/git/custom registry entries excluded as unresolved. Python 3.11+ required only for Cargo parsing. No dependency graph for Cargo yet. Fixed overly broad commerce browser selector and added actual browser data download/closure. CI pending.

Added persistent non-reused customer account IDs (including legacy closure) and credential-epoch checks for session invalidation across independent local server processes. Live Cargo smoke reads pinned sharkdp/hexyl Cargo.lock and checks exact public crate versions through OSV. No package installation. CI pending.

## Current priorities
Visual secondary-page editor, expanded first-party catalog and local account data download/closure are implemented. Cargo public lockfile coverage implemented, but full graph validation remains open. Continue interactive client framework export, additional audited resources, freeform/arbitrary nesting, operator retention/erasure review, additional ecosystems, advanced motion and comprehensive accessibility/security/load testing. No paid integrations or production deployment.

Optional React-client export adds a real bundled React search and reactive cart estimate to the independently runnable site with native forms and server-authoritative totals. Official React and esbuild versions pinned; esbuild MIT notice inspected. No hydration/full SPA, no automatic installation inside Forge. Browser build and interaction tests pending.

Cargo public package dependency edges now resolved against unique lockfile identities and included in SBOM; ambiguous/missing/non-public targets remain unresolved. Workspace root/feature activation still not modeled. React catalog search remains within main landmark, native no-JavaScript cart fallback now tested. CI pending.

Added reversible owner-scoped project archive/restore with optimistic revision invalidation, retained data/history/assets and archived-project dashboard. Archived projects reject stale or current save/duplicate until restored. CI pending.

Operator inbox now shows actual status counts, filters requests/carts by status, and limits each rendered inbox list to 50 entries per page. Contacts and inventory still load in full; this is not production-scale query pagination. Variant stock change audit captures successful allocations, releases and manual adjustments in the same transaction, with recent history in operator UI; no retroactive history fabricated. Added browser archive/restore, status filter and stock audit checks. CI pending.

Added optional Vue interactive catalog/cart build alongside React, with native fallback and local-only script route. Both client adapters now bundle only public item names and variant price/SKU, excluding stock and hidden catalog data. React reset event handling repaired. Browser builds and fallback tests pending.

Browser run 48816542902 built and exercised Vue-client successfully, then failed in the operator test because the new filter and cart action labels overlapped. Scoped cart action selector to its actual form; rerun pending.

Fixed real viewport preview: 390/768/1280 CSS pixel frames retain exact width inside a keyboard-focusable horizontal scroll region, rather than silently shrinking to the dashboard width. Preview generation invalidates on draft/project changes. Added browser width and overflow assertions. Inspected four more exact pinned MDN source files (table semantics, summary, empty shell, inaccessible anti-pattern), all reference-only because table imports are unsupported or examples unsuitable; seven audit records total. No new source imported. CI pending.

Added private reusable authored component snapshots, capped at 100/account, with owner-scoped creation/update/removal, optimistic revision checks and copied values for home and secondary page editors. Removing/updating a preset does not mutate saved project blocks. UI removal requires explicit confirmation. Registry and browser regression tests added; CI pending.

Preset browser run 48919921396 exercised successful save, load, project add and removal, then failed on an outdated status-message assertion. Move assertion immediately after project add; independent project block remains asserted after removal. Registry and Docker passed; browser recheck pending.

Added read-only bounded export ZIP checksum verification with path/duplicate/symlink/encryption checks and exact manifest membership, plus actual static and framework-source archive regression tests and backup/recovery coverage for archived projects/presets. No extraction or execution, no signed authenticity claim. CI pending.

Export verification also rejects Windows device-name paths, trailing-dot aliases, file/directory path collisions and duplicate JSON keys; manifest size limited to 1 MiB. Added regression tests. CI pending.

Added explicit starting grid columns at desktop/tablet/mobile in home and secondary-page visual layout controls. Positions are bounded by effective span inside a 12-column parent; width changes clear impossible starts, request forms remain full width, old auto-layout plans unchanged. Added unit, Chromium map and Firefox/WebKit computed geometry assertions. CI pending. This is grid-based placement, not arbitrary absolute/freeform positioning.

## Current remaining scope
Core local MVP previously verified; interactive React/Vue enhancements, archive, personal component presets, exact responsive viewports, bounded grid positions, stock audit, Cargo graph and ZIP integrity verifier implemented. Full commercial spec remains open: arbitrary-depth/freeform canvas, broader vetted templates and imports, richer interactive framework applications, privacy lifecycle, more ecosystems, advanced motion, and manual accessibility/security/performance reviews. Refer to PROGRESS.md for actual CI. No paid services or deployment.

Next batch: 40 first-party configurable components and 18 layouts, including semantic instruction lists and callouts; customer login session binds to the credential epoch actually verified, preventing a cross-process password rotation race; ZIP verifier restricts compression to stored/deflate and requires an integer manifest version. Regression tests added; CI pending. No upstream code import, production deployment or paid service.

F01/F03/F05 continuation: three pinned MDN form/landmark examples inspected and recorded reference-only (ten total); npm/Pipfile duplicate JSON keys rejected, malformed npm installed paths excluded, ambiguous Python registry names rejected and npm/Cargo edge budgets apply to unresolved edges as well. Static form QA recognizes explicit for/id associations, aria-labelledby references and hidden inputs, with focused tests. Not a full accessible-name or semantic-version solver; CI pending.

Professional builder increment: existing outer/inner groups now support six additional bounded levels, with start/continue, responsive group widths, home and secondary visual controls and undo/redo. Legacy two-level briefs unchanged. Full-width request ancestry enforced. Customer SQLite context managers now explicitly close connections after commit/rollback. Unit and cross-engine browser tests added. CI pending; arbitrary pixel positioning remains deferred.

Added grid-snapped pointer resize handles and Alt+Arrow keyboard resizing on home and page visual maps, preserving undo/redo and full-width request blocks. This changes existing discrete grid widths, not freeform pixel sizing. Expanded original catalog to 48 components and 22 layouts. Deterministic planner now accurately discloses current optional customer, commerce, framework, inventory, multipage and Canvas capabilities. Browser and unit tests pending CI.

F01/F03/F04/F05 continuation: three more pinned MDN image/link examples inspected (13 total, one candidate); original industry starter design and component suggestions surfaced in blueprint/planner with required real-business data prompts, without generating fake blocks. Strict integer lockfile versions and duplicate normalized Python package names checked. Static link-name presence check added (not a full accessible-name algorithm). Regression and live CI pending.

Operator cart inbox now queries bounded pages with consistent SQL status counts and an index on status/id. Explicitly close commerce and acceptance test SQLite connections after transaction commit/rollback. Legacy single-item request inbox and contact directory still use full reads; no production-scale claim. Added 55-order pagination test. CI pending.

Builder layer panels now decode existing layout plans into a temporary hierarchy, move whole groups or individual sibling blocks without changing parent membership, and serialize back to the existing validated format. Home and page controls integrate undo/redo and property selection; existing individual drag behavior remains unchanged. Browser regressions exercise group moves, inner sibling reorder and undo. CI pending. No freeform pixel positioning or unrestricted reparenting.

Operator legacy request inbox now uses bounded SQL pages and consistent status counts; migration creates status/id index. Standalone request functions explicitly close database connections, and schema migration and mutation share a serialized transaction. Original CLI full list preserved. Added 55-request and old-schema regression. Contact directory still unbounded; CI pending.

Layer hierarchy controls now support indent into a preceding group and outdent to the parent level, with empty group removal, eight-level maximum, full-width request guard and undo. Browser regressions exercise round-trip reparenting in home and page editors. CI pending.

Customer contact directory now pages independently in SQL, preserving order status/page navigation, per-contact counts and existing optimistic notes. Customer/order index added; legacy full-list API unchanged. Added 55-contact regression. CI pending. No production-scale guarantee.

Responsive positioning increment: left-edge pointer drag and Shift+Arrow keyboard snapping to bounded grid columns, temporary guide overlay, breakpoint-specific leading flow offsets, undo/redo. Existing right-edge resize preserved. No absolute pixel overlay or arbitrary CSS. Unit/browser regressions added. CI pending.

Reusable sections: private revisioned snapshots of two to five authored components and their validated nested layout. Capture home/page draft, insert independent copies into home/page, preserve existing blocks and enforce component cap; no media, business records or untrusted HTML copied. Backend isolation/export tests and dashboard browser regression added. CI pending.

Global design palette presets (four light schemes), separate heading typography and line height added to design token validation, saved presets, project source and dashboard. Text/link contrast tested for token pairs; browser axe checks exercise the new palettes, cross-engine export checks exercise flow offsets. Not a full manual accessibility assessment. CI pending.

Original UI expansion: 60 configurable components (three new semantic renderers: definition cards, timeline, split definition list) and 28 layouts. All additions use authored facts and validated text, not imported code. CI pending.

React/Vue interactive exports: shared local client helpers connect catalog choices to native request/variant controls, add itemized quantity estimates and explicit cart clearing without clearing customer details. Public commerce enhancement data omitted if request section disabled; stock remains excluded. Native forms remain authoritative. Browser build checks and data minimization tests added. CI pending.

Optional Next-client export combines existing pinned Next static-export adapter with the same isolated React client bundle and native Python business runtime. No Next hydration, Node production runtime or new dependency version. Static Next target retained; licenses and manifest coverage extended. CI pending.

Original shader-ripple integrated effect: fixed WebGL vertex/fragment source with bounded progress/intensity, optional Canvas 2D fallback, source images retained, visibility pause and reduced-motion behavior. Software WebGL and forced fallback browser checks added; no imported shader or new dependency. Actual browser verification pending; not a general 3D engine.

Privacy increment: customer portal history now SQL-paginated at 25 per page, full account export unchanged. New contact audit entries no longer duplicate free text; explicit authenticated CSRF-protected confirmed note cleanup removes current and historical note text for one contact, retains order records and label events, validates revision. No automatic deletion; SQLite deleted bytes/backups not guaranteed erased. Tests pending CI.

Design resource discovery: dashboard now obtains all layout choices from authenticated catalog API (previous hardcoded list exposed only 14), plus multiword case-insensitive search across names, descriptions and IDs for home/page components and layouts. Retain selected choice while filtered, reset search when loading a saved project, revision, starter, plan or reusable component. Browser regression pending.

Original catalog now 72 configurable component entries and 34 layouts; fact-tile and note-stack semantic renderers added. Search UI receives expanded catalog dynamically. New project template resets to grid even after prior filtering. All component/layout generation tests updated. CI pending.

Read-only operator cart retention review added with 30/90/180/365/730 day thresholds, actual terminal status timestamp (not creation), account-linked/unlinked distinction, active and unknown date exclusions, and bounded oldest 25 IDs. No names/emails or automatic erasure; SQLite read-only connection. Unit/browser tests pending.

Motion expansion: original mosaic fragment shader and 36-vertex perspective textured cube with depth test, fixed shader source and bounded controls, Canvas 2D fallbacks. No model loader, user shader source or arbitrary geometry. Software WebGL, changed cube pixels and forced fallback checks added. CI pending.

Builder property increment: responsive padding overrides, bounded minimum heights per breakpoint (never fixed clipping heights), grid self alignment, outlined/accent-line surfaces. Validated class-only CSS, home/page schematic and undo/redo; exact Firefox/WebKit computed style assertions added. CI pending.

Library expansion: 84 configurable entries and 40 layouts, three new render patterns (indexed list, feature pairs, compact native disclosure). Pattern metadata searchable in home/page selectors. No imported code or fabricated copy. All generation tests and dashboard count updated; CI pending.

Research/inventory increment: three further pinned MDN references (visual-heading anti-pattern, long image description, minimal table CSS) inspected reference-only. Manifest duplicate keys and non-object roots rejected, npm/Cargo exact SemVer validated, scoped dot path identities excluded; direct OSV declaration extraction uses shared npm validation. Concurrent lockfile publication now merges current inventory inside serialized transaction. Regression tests and live CI pending.

Interim catalog target reached in source: 100 configurable component entries and 50 layout presets, including three new render patterns (matrix, ordered rail, summary cards). These are not 100 independent rendering engines or 50 complete business applications. All generation/count tests updated. CI pending.

Block style clipboard: copy/paste/reset only validated cosmetic properties and responsive offsets across home/page drafts; no identity, content, widths, columns or group membership copied. Undo support and logout clearing. Browser regression added. Named persistent style presets remain open. CI pending.

Original product-carousel-3d adds depth-tested perspective cards from 2–4 owned images, keyboard-native panel selection, previous/next, zoom and reduced-motion support. Canvas 2D selected-image fallback. Image viewer, not arbitrary 3D product-model reconstruction. Browser pixel-change and fallback checks added; CI pending.

Fixed carousel zoom HTML argument quoting after 8dc049d failed Registry/Docker import tests. No behavior change. Retest pending.

Named block style presets: account-owned bounded cosmetic snapshots, revision-checked update/delete, copy into existing clipboard and paste independently. No content/geometry or automatic changes. Unit and browser tests added; CI pending.

Focused home/page block inspector: selected map/layer highlighting, effective viewport width/start, group depth, spacing, surface and component pattern/row count; shortcut to existing content editor. Read-only summary, no arbitrary CSS. Browser tests pending.

Industry starter page guides: two secondary page suggestions per industry (24), real user-authored body required, same server validation as existing page editor. Duplicate/limit and stale project/session safeguards, no overwrite of existing pages or page editor. Unit generation and browser checks added. CI pending.

Restricted OBJ triangle viewer: 5000 ASCII chars, 128 vertices, 256 faces, positive indices only, normalized coordinates, rejects references/materials/UVs/scripts and degenerate faces, explicit rights and accessible description. Local Canvas perspective rendering with painter sorting, not a general depth-buffered or glTF engine. Inline project snapshot, no new dependency. Validation and browser tests pending CI.

OBJ viewer upgrade: fixed WebGL shader, computed face normals and depth buffer with existing Canvas painter fallback; local .obj file picker reads at most 5000 bytes and requires renewed rights confirmation. Authenticated model validation and saved-project round-trip HTTP coverage, actual browser WebGL and forced fallback tests. No general format/material loading. CI pending.

Go module declaration support: explicit pinned go.mod fetch, conservative require parser, replacement/exclusion/unknown directive exclusion, declared minimum versions only in explicitly requested OSV scans with partial coverage. No workspace resolution, module execution or Go lockfile SBOM inclusion. Pinned Cobra metadata live CI fixture adbc8813901bba65827259daa8e22ff94ec1f30e; no upstream code import. CI pending.

Framework enhancement: React/Vue/Next-client mount live booking review and service-aware native provider filtering. Public data contains only service eligibility and configured duration; no capacity, live availability, customer data or auto-submission. No-JS native validation stays authoritative. Browser scenarios for all three clients and public scope tests added. CI pending.

Canvas drag/drop now uses the validated layout tree; only sibling nodes can reorder and group headings drag whole subtrees. Scoped drag state, target feedback and stale-node rejection, keyboard-equivalent sibling move controls and undo. Explicit indent/outdent remains the only drag-related reparenting mechanism. Chromium regression pending.

CI fixes: explicit accessible provider name and own-property duration lookup; group drag heading is now a keyboard-focusable dedicated button, no text selection, and native browser regression keeps source/target visible to avoid viewport auto-scroll ambiguity. Reverification pending.

Operator daily booking schedule: authenticated local GET page, bounded SQL pagination, accepted/fulfilled allocation snapshots including overnight overlaps, pending/legacy unknown-end entries and status filtering. No customer names or automatic acceptance; not real-time availability. Regression and export HTTP tests pending CI.

Browser regression correction: Playwright's disabled assertion misclassified a native option with disabled/hidden attributes. Check native DOM properties explicitly; retain end-to-end booking and fallback tests.

Restricted glTF 2.0/GLB import: single identity scene/node, indexed POSITION-only triangles with two disjoint tightly packed buffer views, embedded data URI or exact GLB JSON/BIN chunks, 5000 raw bytes and existing geometry caps; rejects external files, transforms, materials, sparse data, extensions and animation. Shared WebGL/Canvas rendering and local file selection; no new runtime dependency. Unit and actual browser export tests pending.

Model appearance controls: four fixed diffuse colors, three view-space light directions and 20–80% ambient intensity; WebGL shader and Canvas fallback use same lighting formula. Author defaults saved, legacy model configs unchanged. No imported material/shader execution or PBR. Dashboard local GLB selection/rights/appearance and browser pixel-change regressions added. CI pending.

Model dashboard prevalidation: clear previous source and rights on new file attempts, give explicit missing rights/description error locally; server continues generic 400 and independently rejects unauthorized/undescribed models. Browser regression rerun pending.

Inline selected component content editor: individually labeled title/row fields, server normalization, explicit apply/discard, no delimiter parsing and stale session/object guards. Home and secondary-page drafts; layout unchanged. Existing sandbox retained; no unrestricted in-frame DOM editing. Browser regression pending.

Selected-block alignment panel: per-viewport start/center/end/auto and explicit sibling width matching, protected request forms and group boundaries, one undo snapshot per batch. Browser tests for home batch matching and page alignment pending.

Inline browser test correction reads actual textarea value as JSON (not textContent); title Enter prevented from submitting outer form and page edit identity checked on asynchronous completion. CI pending.

Alignment checkbox fix: suppress both input and change bubbling to generator so live preview does not recreate the selection panel before the user applies a batch. Browser rerun pending.

Visual component rows: add, duplicate, remove, reorder in inline draft; one–12 rows, explicit apply/discard, controls frozen during server validation, no implicit generator submission. Browser regression pending.

Component duplication uses tree sibling insertion with copied validated geometry and independent content; cross-page clipboard pastes only authored content as root full-width block, cap five, session-only, logout clearing. Structural changes clear layout-only undo history to prevent stale block keys; no cross-account copying. Browser tests pending.

Component deletion now prunes the layout tree rather than removing a flat group-start marker. Surviving groups retain widths and nesting; empty groups removed, component keys remapped. Browser regression duplicates a grouped page block then removes its original start. CI pending.

Unified builder history: bounded 30-step authored component and layout snapshots including enabled state and inspector selection, supports content edits, add/remove/duplicate/paste, section insertion, geometry, layout toggle. Separate home/page draft histories; reset on project/page switch and home external block changes. Not a global project transaction history. Browser regression pending.

Dedicated navigation editor: ordered local page metadata draft, live ordered label preview, visibility, apply/discard, server normalization, stale-session/project guards. Does not delete hidden pages or alter body/components; Home fixed first. No arbitrary external links. CI pending.

Application engine v1: optional versioned quantity-estimate configuration, bounded catalog rates and quantity, fixed add-on, deterministic integer minor-unit calculation, native POST and JSON response, React/Vue/Next-client state with cancellation/invalidation, dashboard authoring and validation. No customer storage or orders; no arbitrary logic or framework-native routing yet. CI pending.

Application logic v1: explicit eligible item set and minimum quantity for add-on, validated by server; interactive clients disable and clear ineligible choices, native fallback explains rule and server rejects invalid submissions. Legacy configs default to all priced items/minimum 1. Authenticated authoring and dashboard save/reopen regression added. CI pending.

0490551 baseline: Registry CI 48940787747, Docker local smoke 48940787765 and Browser smoke 48940787754 completed successfully. F04 estimate transparency: authored unit rates and fixed add-on price shown before submission, native and interactive React/Vue/Next-client results show the server-calculated unit price, items subtotal and add-on, and stale breakdown is cleared on input change. Native/JSON/browser regressions extended, including JavaScript-disabled fallback. No price authority moved to the client, new dependencies, spending or deployment. New CI pending.

024c3b5 baseline fully green: Registry CI 48942132906 (131 tests), Docker 48942132850, Browser 48942132902. F04/F05 visual application rate authoring adds explicit catalog selection, minor-unit price upsert/removal, malformed/duplicate draft guards, visible stale catalog rows, synchronized text and persisted project/revision restoration. Validation responses are guarded against changed drafts/project/session. Browser regression covers editing, removal, malformed raw data and reopen. No new storage schema, dependencies, paid services or deployment. New CI pending.

F04/F05: authenticated draft estimate test endpoint reuses normalize/calculate from the export engine. Dashboard test inputs are transient, explicit, and never saved; result invalidation protects changed project/session/inputs. HTTP and browser coverage for unauthorized access, invalid eligibility, tampered price and valid server subtotal. No new dependencies or deployment. CI pending.

e3a8771 baseline fully green: Registry 48943110698, Docker 48943110616, Browser 48943110725. F04/F05 adds bounded per-unit add-on billing (legacy fixed default), server-authoritative integer totals, native and interactive export pricing disclosure, and visual nonempty eligible-item subset editing synchronized with the existing text configuration. Unit and browser regressions include legacy compatibility, invalid modes, quantity rules, JavaScript-disabled export and saved project reopening. No new dependencies, spending or deployment. CI pending.

31884f4 baseline fully green: Registry 48943929323, Docker 48943929292, Browser 48943929257. F04 quantity pricing adds optional item-specific all-units tiers, highest qualifying threshold, bounded integer minor units, duplicate/limit validation and deterministic ordering. Dashboard text authoring, persisted drafts, server test and native/interactive exports share the same calculation; published schedule is visible before submission. Legacy configurations without tiers are unchanged. Unit and browser regressions extended; latest CI pending. No new dependencies, spending or deployment.

47f33b2 baseline fully green: Registry 48945825386, Docker 48945825227, Browser 48945825248. F05 visual quantity-tier editor supports priced item selection, add/update/remove by item and threshold, malformed draft guards, stale tier visibility, bounded authoring, text synchronization and project/revision restore. No change to server pricing semantics or export schema. Browser coverage exercises apply/edit/remove, malformed recovery and saved project reopening. New CI pending; no spending or deployment.

F04 multiple estimate options: legacy single add-on plus up to three additional stable-ID options, independent fixed/per-unit prices and eligibility, validated server totals and selected option breakdown, native and interactive exports, dashboard JSON authoring and transient test IDs. Existing six-field native form bound accommodates the maximum. Regression tests cover malformed and duplicate IDs, independent conditions, framework and no-JS results. Visual authoring for additional options remains deferred; full commercial scope incomplete. No dependencies, spending or deployment. CI pending.

725638e fully green: Registry 48946921775, Docker 48946921783, Browser 48946921864. Multiple add-on bb1fbc8 Registry 48947131426 and Docker 48947131532 passed; browser pending at observation. Visual additional-option editor adds bounded ID-based upsert/removal, fixed/per-unit billing and optional eligible-item lists, malformed JSON/duplicate-ID guards and saved draft restoration, with browser regression. README and roadmap now describe actual estimate authoring scope and commercial gaps. Latest CI pending. No new dependencies, spending or deployment.

F05 generated-source QA adds explicit POST-only business request checks, rejects submit-control overrides and reports unresolved local fragment anchors. Independent unit regressions cover bad methods, overridden action/method/encoding/target/validation, missing fragments and three generated industry fixtures. These bounded source checks are not full accessibility or production security certification. CI pending.

095bc05 baseline fully green: Registry 48947488784, Docker 48947488745, Browser 48947488771. F05 application draft undo/redo preserves raw text/JSON (including invalid drafts), captures visual edits through canonical field events, clears redo on branching and resets on project load/revision/logout. Thirty entries per direction; does not undo external catalog or layout edits. Test outputs and stale validation responses are invalidated. Browser tests exercise remove/undo/redo, malformed drafts, branch and reopen. F04 planner capability descriptions updated for actual pricing tiers, add-ons and framework estimate enhancement, with regression assertion. Latest CI pending; no spending or deployment.

F02/F05 library expansion: 120 first-party configurable entries, adding 20 authored-content variants over four new semantic renderers (editorial dossier, option panels, stage path and reference ledger). New responsive CSS, escaped authored text, static QA coverage for all catalog entries and browser axe/overflow checks at 390, 768 and 1280 widths for the four patterns. These are content components, not live availability/stock/tracking widgets or 120 distinct implementations. Latest CI pending. No third-party code, dependencies, spending or deployment.

818b67a baseline fully green: Registry 48950272206, Docker 48950272856, Browser 48950272129. F02/F05 adds ten first-party responsive CSS layouts (60 total), including editorial duet and asymmetric service workbench with full-width request forms; custom canvas remains authoritative. All layouts undergo static generation checks; ten new layouts have Chromium 390/768/1280 navigation, request control and overflow tests. F04 planner recognizes explicitly requested editorial duet, service workbench and catalog workshop. These are CSS layouts, not full bespoke applications; no third-party code, dependencies, spending or deployment. Latest CI pending.


ad4f8c7 Registry 48950669424 and Docker 48950669432 passed; Browser 48950669504 failed at browser_checks.py line 91 because the fixture still expected 50 layouts. Corrected to 60 with new-layout and 120-component assertions; rerun pending. No application behavior removed.

F02/F04 expands all twelve existing industry starter packs with a third fact-only page guide and two additional component recommendations (36 guides total, five suggestions per pack). Explicit validated layout IDs now override generic style heuristics in brief planning. Estimate requirements prompt for actual rates and recommend disclosure components; no business claims or prices are inferred. Unit and browser tests cover guide counts, new authored guide selection, layout precedence, rejected unknown/duplicate fields and estimate suggestions. CI pending; no new dependencies, spending or deployment.

F04 customer lifecycle: operator-only contact directory filters by validated operational label, including default unlabeled contacts. Bounded SQL pagination and filtered totals preserve individual order counts; contact pagination and order navigation retain the selected label. No personal search terms in URLs and no new data collection. Unit and standalone Chromium tests cover empty/matching filters and invalid values. CI pending; no spending or deployment.


1b69318 Registry 48951022704 and Docker 48951022702 failed due to test_forge_blueprints.py expecting three rather than five original component suggestions. Updated count and uniqueness assertions; rerun pending. No behavior removed.

## Current continuation checkpoint
Core local MVP remains verified. Recent F01–F05 work and exact CI evidence: PROJECT_HANDOFF.md, PROGRESS.md, ROADMAP.md and docs/research/mandatory-reference-boundary-audit.md. Remaining: full mandatory repository and library security/licensing audits, production-grade tenant identity and persistence, complete dependency resolution, general-purpose application and framework editing, advanced video/3D and production QA. NuGet source provenance unresolved; no public OSV queries for those identities. Payments, paid services and production deployment disabled. Routine engineering authorized; do not treat that as legal authorization to redistribute third-party code or enable spending.
