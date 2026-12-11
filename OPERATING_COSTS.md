# Operating costs and limits
Local MVP provisions no hosting, managed database, object storage, paid AI, media generation, external paid APIs or monitoring subscriptions. Required runtime is local Python/SQLite. Existing machine electricity/disk/network and GitHub Actions usage are not measured here. GitHub quota and billing settings are not verified; do not assume unlimited free CI. No upgrades or purchases authorized.
| Category | Current configuration | Incremental provisioned monthly cost |
|---|---|---|
| Hosting/database/storage | local machine/SQLite | no new service |
| Background jobs | explicit local queue | no new service |
| Browser QA | local Chromium/existing Actions | quota-dependent |
| AI/media | disabled | no new service |
| External API | GitHub public metadata/read-only workflow token | quota-limited |
| Monitoring/bandwidth | local logs/existing network | not measured |
Production estimates require chosen providers, geography, traffic, render volume, retention and API budgets; do not fabricate dollar estimates.
