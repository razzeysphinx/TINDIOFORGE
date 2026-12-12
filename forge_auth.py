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
            result=self.db.execute("INSERT INTO session SELECT ?,username,? FROM account WHERE username=? AND salt=? AND digest=?",(self.key(token),int(time.time())+3600,username,salt,digest))
            if result.rowcount!=1:
                raise PermissionError("Credentials changed")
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
    def session_summary(self,token):
        username,_=self.identity(token)
        now=int(time.time())
        row=self.db.execute("SELECT s.expires,(SELECT count(*) FROM session WHERE username=s.username AND expires>?) FROM session s WHERE s.digest=? AND s.username=? AND s.expires>?",(now,self.key(token),username,now)).fetchone()
        if not row:
            raise PermissionError("Invalid session")
        return {"active_sessions":row[1],"current_expires":row[0]}

    def revoke_other_sessions(self,token):
        username,_=self.identity(token)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self.identity(token)
            result=self.db.execute("DELETE FROM session WHERE username=? AND digest<>?",(username,self.key(token)))
        return {"revoked":result.rowcount}

    def change_password(self,token,current_password,new_password):
        username,_=self.identity(token)
        if not isinstance(current_password,str) or len(current_password)>256 or not isinstance(new_password,str) or not 12<=len(new_password)<=256 or new_password==current_password:
            raise ValueError("Invalid password change")
        self.throttle()
        salt,digest=self.db.execute("SELECT salt,digest FROM account WHERE username=?",(username,)).fetchone()
        if not hmac.compare_digest(self.derive(current_password,salt),digest):
            raise PermissionError("Invalid credentials")
        new_salt=secrets.token_bytes(16)
        new_digest=self.derive(new_password,new_salt)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            result=self.db.execute("UPDATE account SET salt=?,digest=? WHERE username=? AND digest=? AND EXISTS (SELECT 1 FROM session WHERE digest=? AND username=? AND expires>?)",(new_salt,new_digest,username,digest,self.key(token),username,int(time.time())))
            if result.rowcount!=1:
                raise PermissionError("Credentials or session changed")
            self.db.execute("DELETE FROM session WHERE username=?",(username,))
        return {"changed":True}

    def logout(self, token):
        with self.db:
            self.db.execute("DELETE FROM session WHERE digest=?",(self.key(token),))
