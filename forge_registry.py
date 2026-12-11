"""Local registry proof of concept; no network or external code execution."""
import sqlite3
import re

class Registry:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS resource (
          id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL,
          category TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS version (
          resource_id INTEGER NOT NULL REFERENCES resource(id),
          sha TEXT NOT NULL, license TEXT NOT NULL,
          PRIMARY KEY(resource_id, sha)
        );
        """)
    def register(self, name, category, sha, license):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", name):
            raise ValueError("Expected owner/repository")
        if not re.fullmatch(r"[a-f0-9]{40}", sha):
            raise ValueError("Expected immutable commit SHA")
        if not category.strip() or not license.strip():
            raise ValueError("Category and license required")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO resource(name,category) VALUES (?,?)", (name.lower(),category))
            rid = self.db.execute("SELECT id FROM resource WHERE name=?", (name.lower(),)).fetchone()[0]
            self.db.execute("INSERT OR IGNORE INTO version VALUES (?,?,?)", (rid,sha,license))
            if self.db.execute("SELECT license FROM version WHERE resource_id=? AND sha=?", (rid,sha)).fetchone()[0] != license:
                raise ValueError("Conflicting license evidence")
        return rid
    def search(self, query=""):
        return self.db.execute("SELECT name,category,sha,license FROM resource JOIN version ON resource.id=version.resource_id WHERE instr(name,?)>0 ORDER BY name,sha", (query.lower(),)).fetchall()
    def close(self):
        self.db.close()
