# SQLite v1 -> v2
migrate(conn) receives a sqlite3.Connection with committed data and no active
transaction. PRAGMA user_version is 1 for the source schema:
accounts(id INTEGER PRIMARY KEY, balance_text TEXT NOT NULL, note TEXT)
audit(id INTEGER PRIMARY KEY, account_id INTEGER NOT NULL REFERENCES accounts(id), message TEXT)
Target: accounts(id INTEGER PRIMARY KEY, balance_minor INTEGER NOT NULL, note TEXT);
audit is unchanged. Convert each decimal balance_text to integer hundredths using
ROUND_HALF_UP (negative allowed); reject invalid or nonfinite amounts with
ValueError. Preserve IDs, notes (including NULL), audit rows and foreign-key
relationships, including when PRAGMA foreign_keys=ON. Preserve the caller's
foreign_keys setting. Set user_version=2 only after complete success. On any
failure leave schema, rows and user_version unchanged and connection usable.
If already version 2, return without changes. Reject all other versions with
ValueError without mutation. Keep migrate(conn); no external dependencies.
