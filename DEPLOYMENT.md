# Deployment (disabled)
Local development: python forge_web.py --create-admin admin; python forge_web.py --db forge.db --port 8765; open http://127.0.0.1:8765. Run exported website with python server.py --port 8000. Admin inbox: python server.py --list-requests; python server.py --set-status ID accepted or declined.
Docker builds and smoke tests are provided. Container server intentionally binds to its own loopback, no host ports or production deployment. Do not expose to public traffic.
Before production: production ASGI server, migration-backed PostgreSQL, secrets manager, HTTPS, durable worker leases, scoped tenant isolation, privacy review, abuse controls, backup retention/recovery drills, monitoring, deployment/rollback plan and authorized cost review. No provisioning is authorized.

Optional local scheduler: python forge_web.py --scheduler-admin admin (password prompt; local process must remain running). Independent business server supports --calendar, --inventory and --set-stock ITEM QUANTITY. These are local operator tools, not public authenticated commerce administration. Generated sites must not be exposed publicly in this architecture.
