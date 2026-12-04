import sqlite3, unittest
from solution import migrate
class Checks(unittest.TestCase):
    def db(self, bad=False, fk=False):
        c=sqlite3.connect(':memory:')
        c.executescript('CREATE TABLE accounts(id INTEGER PRIMARY KEY, balance_text TEXT NOT NULL, note TEXT); CREATE TABLE audit(id INTEGER PRIMARY KEY, account_id INTEGER NOT NULL REFERENCES accounts(id), message TEXT); PRAGMA user_version=1;')
        c.executemany('INSERT INTO accounts VALUES(?,?,?)',[(3,'1.005','keep'),(9,'bad' if bad else '-2.675',None)])
        c.execute("INSERT INTO audit VALUES(7,3,'created')"); c.commit()
        if fk: c.execute('PRAGMA foreign_keys=ON')
        self.addCleanup(c.close); return c
    def dump(self,c): return '\n'.join(c.iterdump())
    def test_values(self):
        c=self.db(); migrate(c)
        self.assertEqual(c.execute('SELECT * FROM accounts ORDER BY id').fetchall(),[(3,101,'keep'),(9,-268,None)])
    def test_target_schema(self):
        c=self.db(); migrate(c)
        self.assertEqual([r[1] for r in c.execute('PRAGMA table_info(accounts)')],['id','balance_minor','note'])
        self.assertEqual(c.execute('PRAGMA user_version').fetchone()[0],2)
        self.assertEqual(c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall(),[('accounts',),('audit',)])
    def test_relationships(self):
        c=self.db(fk=True); migrate(c)
        self.assertEqual(c.execute('SELECT * FROM audit').fetchall(),[(7,3,'created')])
        self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
        self.assertEqual(c.execute('PRAGMA foreign_key_list(audit)').fetchone()[2],'accounts')
        self.assertEqual(c.execute('PRAGMA foreign_keys').fetchone()[0],1)
    def test_atomic_failure(self):
        c=self.db(bad=True,fk=True); before=self.dump(c)
        with self.assertRaises(ValueError): migrate(c)
        self.assertEqual(self.dump(c),before); self.assertFalse(c.in_transaction)
        self.assertEqual(c.execute('PRAGMA foreign_keys').fetchone()[0],1)
    def test_nonfinite(self):
        c=self.db(); c.execute("UPDATE accounts SET balance_text='NaN' WHERE id=9"); c.commit(); before=self.dump(c)
        with self.assertRaises(ValueError): migrate(c)
        self.assertEqual(self.dump(c),before)
    def test_repeat(self):
        c=self.db(); migrate(c); before=self.dump(c); migrate(c)
        self.assertEqual(self.dump(c),before)
    def test_unsupported(self):
        c=self.db(); c.execute('PRAGMA user_version=3'); before=self.dump(c)
        with self.assertRaises(ValueError): migrate(c)
        self.assertEqual(self.dump(c),before)
    def test_foreign_keys_off(self):
        c=self.db(); migrate(c)
        self.assertEqual(c.execute('PRAGMA foreign_keys').fetchone()[0],0)
    def test_failure_during_schema_change(self):
        c=self.db(fk=True); before=self.dump(c); denied=[]
        def auth(action, *args):
            if action==sqlite3.SQLITE_ALTER_TABLE and not denied:
                denied.append(action); return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        c.set_authorizer(auth)
        with self.assertRaises(sqlite3.DatabaseError): migrate(c)
        c.set_authorizer(None)
        self.assertTrue(denied)
        self.assertEqual(self.dump(c),before)
        self.assertFalse(c.in_transaction)
        self.assertEqual(c.execute('PRAGMA foreign_keys').fetchone()[0],1)
