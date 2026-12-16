import os
import sys
import tempfile
import unittest
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import mossh_accounts as auth
class AccountTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=auth.Accounts(Path(self.tmp.name)/"accounts.sqlite3")
    def tearDown(self):
        self.tmp.cleanup()
    def test_invite_lifecycle(self):
        invite=self.db.invite()
        self.db.register(invite,"Fabio","strong-password-123")
        with self.assertRaises(ValueError): self.db.register(invite,"second","strong-password-456")
        with self.assertRaises(ValueError): self.db.login("fabio","wrong-password-123")
        session=self.db.login("FABIO","strong-password-123")
        self.assertEqual(self.db.session(session),"fabio")
        self.db.set_active("fabio",False)
        self.assertIsNone(self.db.session(session))
        with self.assertRaises(ValueError): self.db.login("fabio","strong-password-123")
        self.db.set_active("fabio",True)
        self.assertIsNone(self.db.session(session))
        session=self.db.login("fabio","strong-password-123")
        self.db.logout(session)
        self.assertIsNone(self.db.session(session))
    def test_expiration_and_storage(self):
        invite=self.db.invite()
        with self.db.db() as db:
            db.execute("UPDATE invites SET expires=0")
        with self.assertRaises(ValueError): self.db.register(invite,"fabio","strong-password-123")
        invite=self.db.invite()
        self.db.register(invite,"fabio","strong-password-123")
        session=self.db.login("fabio","strong-password-123")
        other=auth.Accounts(self.db.path)
        self.assertEqual(other.session(session),"fabio")
        with self.db.db() as db:
            self.assertNotEqual(db.execute("SELECT password FROM users").fetchone()[0],"strong-password-123")
            self.assertNotEqual(db.execute("SELECT token FROM sessions").fetchone()[0],session)
            db.execute("UPDATE sessions SET expires=0")
        self.assertIsNone(other.session(session))
    def test_cancel_and_no_public_registration(self):
        invite=self.db.invite()
        self.db.cancel_invites()
        with self.assertRaises(ValueError): self.db.register(invite,"fabio","strong-password-123")
        with self.assertRaises(ValueError): self.db.register("x"*43,"fabio","strong-password-123")
        self.assertEqual(self.db.users(),[])
if __name__=="__main__": unittest.main()
