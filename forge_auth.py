"""Local account and expiring bearer session storage."""
import hashlib
import hmac
import secrets
import time

class Auth:
    def __init__(self, registry):
        self.db = registry.db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS account (
          username TEXT PRIMARY KEY, salt BLOB NOT NULL, digest BLOB NOT NULL,
          role TEXT NOT NULL CHECK(role IN ('admin','viewer'))
        );
        CREATE TABLE IF NOT EXISTS session (
          digest TEXT PRIMARY KEY, username TEXT NOT NULL REFERENCES account(username),
          expires INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS login_attempt (attempted_at REAL NOT NULL);
        """)
    @staticmethod
    def derive(password, salt):
        return hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1)
    def create_account(self, username, password, role="viewer"):
        if not username.strip() or len(username)>100 or not 12<=len(password)<=256 or role not in ("admin","viewer"):
            raise ValueError("Invalid account")
        salt=secrets.token_bytes(16)
        with self.db:
            self.db.execute("INSERT INTO account VALUES (?,?,?,?)",(username,salt,self.derive(password,salt),role))
    def throttle(self):
        now=time.time()
        with self.db:
            self.db.execute('DELETE FROM login_attempt WHERE attempted_at<=?',(now-60,))
            if self.db.execute('SELECT count(*) FROM login_attempt').fetchone()[0]>=10:
                raise BlockingIOError('Login rate limit')
            self.db.execute('INSERT INTO login_attempt VALUES (?)',(now,))
    def login(self, username, password):
        if not isinstance(username,str) or not isinstance(password,str) or len(username)>100 or len(password)>256:
            raise PermissionError("Invalid credentials")
        row=self.db.execute("SELECT salt,digest FROM account WHERE username=?",(username,)).fetchone()
        salt,digest=row if row else (bytes(16),bytes(64))
        if not hmac.compare_digest(self.derive(password,salt),digest) or not row:
            raise PermissionError("Invalid credentials")
        token=secrets.token_urlsafe(32)
        with self.db:
            self.db.execute("DELETE FROM session WHERE expires<=?",(int(time.time()),))
            self.db.execute("INSERT INTO session VALUES (?,?,?)",(self.key(token),username,int(time.time())+3600))
        return token
    @staticmethod
    def key(token):
        return hashlib.sha256(token.encode()).hexdigest()
    def identity(self, token):
        row=self.db.execute("SELECT account.username,role FROM session JOIN account USING(username) WHERE session.digest=? AND expires>?",(self.key(token),int(time.time()))).fetchone()
        if not row:
            raise PermissionError("Invalid session")
        return row
    def renew_scheduler_session(self,token):
        # Internal-only: invoked by the explicitly started local process; not an HTTP route.
        _,role=self.identity(token)
        if role!='admin':
            raise PermissionError('Administrator required')
        with self.db:
            self.db.execute('UPDATE session SET expires=? WHERE digest=?',(int(time.time())+3600,self.key(token)))
    def logout(self, token):
        with self.db:
            self.db.execute("DELETE FROM session WHERE digest=?",(self.key(token),))
