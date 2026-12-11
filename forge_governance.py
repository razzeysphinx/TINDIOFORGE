"""Persistent review workflow for the local registry."""
from forge_policy import eligible, Review
import json

class Governance:
    def __init__(self, registry):
        self.db = registry.db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS review_event (
          id INTEGER PRIMARY KEY, resource_id INTEGER NOT NULL,
          sha TEXT NOT NULL, decision TEXT NOT NULL CHECK(decision IN ('approved','rejected')),
          evidence TEXT NOT NULL, reviewer TEXT NOT NULL,
          created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY(resource_id,sha) REFERENCES version(resource_id,sha)
        );
        """)
    def decide(self, resource_id, sha, review, approve, role):
        if role != "admin":
            raise PermissionError("Administrator required")
        if not isinstance(review, Review) or not review.reviewer.strip():
            raise ValueError("Reviewer required")
        if approve and not eligible(review):
            raise ValueError("Review evidence insufficient")
        if approve and self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='vulnerability_report'").fetchone():
            row=self.db.execute("SELECT result FROM vulnerability_report WHERE resource_id=? AND sha=?",(resource_id,sha)).fetchone()
            if row and json.loads(row[0]).get("matches",0)>0:
                raise ValueError("Known advisory matches; use a remediated version or keep quarantined")
        if approve and self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='advisory_scan'").fetchone():
            scans=self.db.execute("SELECT status,results FROM advisory_scan WHERE resource_id=? AND sha=? AND id>COALESCE((SELECT MAX(id) FROM advisory_scan WHERE resource_id=? AND sha=? AND status='completed'),0) ORDER BY id DESC",(resource_id,sha,resource_id,sha)).fetchall()
            if any(status=="queued" for status,_ in scans):
                raise ValueError("Complete or cancel the advisory scan before approving")
            if any(r["advisories"] for status,results in scans if status in {"cancelled","stale"} for r in json.loads(results)):
                raise ValueError("Incomplete scan contains advisory matches; complete a new scan")
        with self.db:
            self.db.execute("INSERT INTO review_event(resource_id,sha,decision,evidence,reviewer) VALUES (?,?,?,?,?)",
                (resource_id,sha,"approved" if approve else "rejected",json.dumps(vars(review)),review.reviewer))
    def status(self, resource_id, sha):
        row = self.db.execute("SELECT decision FROM review_event WHERE resource_id=? AND sha=? ORDER BY id DESC LIMIT 1",(resource_id,sha)).fetchone()
        return row[0] if row else "quarantined"
