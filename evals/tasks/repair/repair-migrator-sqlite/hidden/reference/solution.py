from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

def migrate(conn):
    version=conn.execute('PRAGMA user_version').fetchone()[0]
    if version==2: return
    if version!=1: raise ValueError('version')
    rows=[]
    for ident,value,note in conn.execute('SELECT id,balance_text,note FROM accounts'):
        try:
            n=Decimal(value)
            if not n.is_finite(): raise ValueError('nonfinite')
            minor=int((n*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
        except InvalidOperation as e: raise ValueError('balance') from e
        rows.append((ident,minor,note))
    fk=conn.execute('PRAGMA foreign_keys').fetchone()[0]
    conn.execute('PRAGMA foreign_keys=OFF')
    try:
        conn.execute('BEGIN')
        conn.execute('CREATE TABLE accounts_new(id INTEGER PRIMARY KEY, balance_minor INTEGER NOT NULL, note TEXT)')
        conn.executemany('INSERT INTO accounts_new VALUES(?,?,?)',rows)
        conn.execute('DROP TABLE accounts')
        conn.execute('ALTER TABLE accounts_new RENAME TO accounts')
        if conn.execute('PRAGMA foreign_key_check').fetchall(): raise ValueError('foreign keys')
        conn.execute('PRAGMA user_version=2'); conn.commit()
    except Exception:
        conn.rollback(); raise
    finally:
        conn.execute('PRAGMA foreign_keys='+str(fk))
