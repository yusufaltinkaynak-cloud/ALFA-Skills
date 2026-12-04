# Billing boundary
adapt(rows) returns a list of ledger dicts, in input order, without mutating rows.
Provider: id is a string (keep leading zeroes); total is a decimal string in
major units; currency is USD or JPY; placed_at is an ISO8601 timestamp with an
explicit timezone (Z is allowed). ledger: {id, amount_minor, currency, day}.
amount_minor is an integer: USD has 2 fractional digits, JPY has 0. Round excess
precision with decimal ROUND_HALF_UP (including negative refunds); never use
binary floating point for money. day is the UTC calendar date YYYY-MM-DD.
Reject unsupported currencies, non-finite/invalid amounts, and naive or invalid
timestamps with ValueError. Empty input returns []. Extra provider fields are
ignored. Keep adapt(rows) and do not change the ledger format.
