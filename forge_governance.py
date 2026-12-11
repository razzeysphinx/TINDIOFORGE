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
        with self.db:
            self.db.execute("INSERT INTO review_event(resource_id,sha,decision,evidence,reviewer) VALUES (?,?,?,?,?)",
                (resource_id,sha,"approved" if approve else "rejected",json.dumps(vars(review)),review.reviewer))
    def status(self, resource_id, sha):
        row = self.db.execute("SELECT decision FROM review_event WHERE resource_id=? AND sha=? ORDER BY id DESC LIMIT 1",(resource_id,sha)).fetchone()
        return row[0] if row else "quarantined"
