# MVP acceptance tracking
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
