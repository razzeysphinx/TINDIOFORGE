# Testing and acceptance
- Unit/HTTP/standalone integration: `python -m unittest discover -v`.
- Browser: create a venv, install playwright==1.51.0, run `python -m playwright install chromium`, then browser_checks.py, browser_export_checks.py, browser_motion_checks.py and browser_motion_lab_checks.py.
- Axe: test-only install `npm install --ignore-scripts --no-audit --no-fund --prefix .qa axe-core@4.14.1`, set FORGE_AXE_PATH to .qa/node_modules/axe-core/axe.min.js, and run browser_a11y_checks.py. Test dependency does not ship in generated projects.
- Docker: `docker build -t forge-local .`; `docker run --rm forge-local python -m unittest discover -v`.
- Live checks: live discovery/import and integrated acceptance (see current .github/workflows definitions), public GitHub and OSV. Optional read-only FORGE_GITHUB_TOKEN; CI uses existing scoped workflow token. Never commit secrets.

PROGRESS.md lists exact observed run IDs. ACCEPTANCE.md maps all twenty local MVP requirements to verified scope. Browser checks use actual Chromium and two viewport widths, not cross-browser/device certification. Static QA and automated axe are not full WCAG conformance; review incomplete nodes manually. Browser fixtures and local payload checks are not production load/performance guarantees.
