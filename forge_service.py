"""Authenticated local application service; no public HTTP exposure."""
from forge_auth import Auth
from forge_governance import Governance
from forge_policy import Review

class ForgeService:
    def __init__(self, registry):
        self.registry=registry
        self.auth=Auth(registry)
        self.governance=Governance(registry)
    def register(self, token, name, category, sha, license):
        _,role=self.auth.identity(token)
        if role!="admin":
            raise PermissionError("Administrator required")
        return self.registry.register(name,category,sha,license)
    def search(self, token, query=""):
        self.auth.identity(token)
        return self.registry.search(query)
    def review(self, token, resource_id, sha, license_class, license_evidence, security_evidence, test_evidence, approve):
        username,role=self.auth.identity(token)
        if type(approve) is not bool:
            raise ValueError("Decision must be boolean")
        review=Review(license_class,license_evidence,security_evidence,test_evidence,username)
        self.governance.decide(resource_id,sha,review,approve,role)

    def catalog(self, token, query=""):
        self.auth.identity(token)
        rows=self.registry.db.execute("SELECT resource.id,name,category,sha,license FROM resource JOIN version ON resource.id=version.resource_id WHERE instr(name,?)>0 OR instr(lower(category),?)>0 OR instr(lower(license),?)>0 ORDER BY name,sha",(query.lower(),query.lower(),query.lower())).fetchall()
        return [dict(id=rid,name=name,category=category,sha=sha,license=license,status=self.governance.status(rid,sha)) for rid,name,category,sha,license in rows]
