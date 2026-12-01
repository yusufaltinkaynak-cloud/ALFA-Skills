# Test design cheat sheet

## Equivalence partitions
Split each input into classes the spec treats the same; test one value per class.
Example `discount(age)`: child (<13), teen (13-17), adult (18-64), senior (65+), invalid (<0).

## Boundary values
For each limit L test L-1, L, L+1 (or the smallest step). Off-by-one bugs live here.
Also: empty collection, one element, maximum size, first/last position.

## Error paths
Every documented exception or error return gets a test asserting the exact type
and, where specified, the message. Check that no partial side effects remain.

## Special values
`0, -1, None, "", " ", "ß/İ/ı" (unicode case), NaN, inf, very long strings,
duplicates, unsorted input, already-sorted input, reversed input`.

## Properties (property-based testing)
- Round trip: `decode(encode(x)) == x`
- Invariant: output sorted / same multiset / total conserved
- Idempotence: `f(f(x)) == f(x)`
- Oracle: compare with a slow but obviously correct implementation
Python: `hypothesis`; JS: `fast-check`.

## State and time
Freeze clocks, seed random, use temp dirs, isolate env vars.

## Mutation testing
A mutant is the code with one small fault (`<` -> `<=`, `+` -> `-`, `True` ->
`False`, constant +1, removed statement). A good suite fails for each mutant.
Mutation score = killed / (total - equivalent).
