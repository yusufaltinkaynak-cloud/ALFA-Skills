from decimal import Decimal

def migrate(conn):
    conn.execute('ALTER TABLE accounts RENAME TO accounts_old')
    conn.execute('CREATE TABLE accounts(id INTEGER PRIMARY KEY, balance_minor INTEGER NOT NULL, note TEXT)')
    for ident, balance, note in conn.execute('SELECT * FROM accounts_old'):
        conn.execute('INSERT INTO accounts VALUES(?,?,?)',(ident,int(Decimal(balance)*100),note))
    conn.execute('DROP TABLE accounts_old')
    conn.execute('PRAGMA user_version=2')
    conn.commit()
