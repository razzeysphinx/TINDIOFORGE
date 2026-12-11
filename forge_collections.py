"""Account-scoped collections of pinned resource versions."""
class Collections:
    def __init__(self, service):
        self.service=service
        self.db=service.registry.db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS collection_item (
          username TEXT NOT NULL REFERENCES account(username),
          collection TEXT NOT NULL,
          resource_id INTEGER NOT NULL,
          sha TEXT NOT NULL,
          PRIMARY KEY(username,collection,resource_id,sha),
          FOREIGN KEY(resource_id,sha) REFERENCES version(resource_id,sha)
        );
        """)
    def add(self, token, collection, resource_id, sha):
        username,_=self.service.auth.identity(token)
        collection=collection.strip()
        if not 1<=len(collection)<=100:
            raise ValueError("Invalid collection name")
        with self.db:
            self.db.execute("INSERT INTO collection_item VALUES (?,?,?,?) ON CONFLICT DO NOTHING",(username,collection,resource_id,sha))
    def remove(self, token, collection, resource_id, sha):
        username,_=self.service.auth.identity(token)
        with self.db:
            self.db.execute("DELETE FROM collection_item WHERE username=? AND collection=? AND resource_id=? AND sha=?",(username,collection,resource_id,sha))
    def list(self, token):
        username,_=self.service.auth.identity(token)
        return [dict(collection=c,id=i,sha=s,name=n) for c,i,s,n in self.db.execute("SELECT collection,resource_id,sha,name FROM collection_item JOIN resource ON resource.id=resource_id WHERE username=? ORDER BY collection,name,sha",(username,))]
