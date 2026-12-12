import unittest
from forge_registry import Registry
from forge_service import ForgeService

class LocalAuthTests(unittest.TestCase):
    def test_login_rechecks_credentials_before_issuing_session(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            first=Registry(Path(tmp)/"forge.db")
            second=Registry(Path(tmp)/"forge.db")
            try:
                auth=ForgeService(first).auth
                concurrent=ForgeService(second).auth
                auth.create_account("owner","long-password-1")
                token=concurrent.login("owner","long-password-1")
                derive=auth.derive
                def rotate_during_verification(password,salt):
                    result=derive(password,salt)
                    concurrent.change_password(token,"long-password-1","new-password-123")
                    return result
                with patch.object(auth,"derive",side_effect=rotate_during_verification):
                    with self.assertRaises(PermissionError):
                        auth.login("owner","long-password-1")
                self.assertEqual(first.db.execute("SELECT count(*) FROM session").fetchone()[0],0)
                self.assertEqual(auth.identity(auth.login("owner","new-password-123")),("owner","viewer"))
            finally:
                second.close()
                first.close()

    def test_password_rotation_and_session_revocation(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        auth=ForgeService(r).auth
        auth.create_account("a","long-password-1","admin")
        auth.create_account("b","long-password-2")
        first=auth.login("a","long-password-1")
        second=auth.login("a","long-password-1")
        other=auth.login("b","long-password-2")
        self.assertEqual(auth.session_summary(first)["active_sessions"],2)
        self.assertEqual(auth.revoke_other_sessions(first),{"revoked":1})
        with self.assertRaises(PermissionError):
            auth.identity(second)
        second=auth.login("a","long-password-1")
        with self.assertRaises(PermissionError):
            auth.change_password(first,"wrong","new-password-123")
        self.assertEqual(auth.session_summary(first)["active_sessions"],2)
        with self.assertRaises(ValueError):
            auth.change_password(first,"long-password-1","short")
        self.assertEqual(auth.change_password(first,"long-password-1","new-password-123"),{"changed":True})
        for token in (first,second):
            with self.assertRaises(PermissionError):
                auth.identity(token)
        self.assertEqual(auth.identity(other),("b","viewer"))
        with self.assertRaises(PermissionError):
            auth.login("a","long-password-1")
        self.assertEqual(auth.identity(auth.login("a","new-password-123")),("a","admin"))
