# TINDIO FORGE
Build Anything. Start Ahead.

Local registry prototype. Python 3.10+; no external dependencies.
Run `python -m unittest discover -v`.

Current capabilities: persistent repository/version registration, search, review evidence and per-version quarantine/approval/rejection history.
The governance role argument is an internal interface, not authenticated identity. Do not expose it over HTTP until authentication and authorization are integrated. Evidence is reviewer-supplied, not independently validated.
No external code execution, paid integrations or deployment.
F01 and F02 remain incomplete; F03–F05 are not complete. This is not a production application.

## Local workflow
Create an administrator with `python forge_web.py --create-admin admin`, then run `python forge_web.py` and open http://127.0.0.1:8765. Save projects, preview and export ZIP files. Extract an export and run `python server.py` for local customer request intake. Requests are not confirmed bookings or paid orders.

## Container verification
`docker build -t forge-local .` builds a local test image. `docker run --rm forge-local python -m unittest discover -v` runs tests. The container server intentionally binds to its own loopback; no public ports or deployment are configured.
