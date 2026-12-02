`shipping.py` calculates parcel shipping quotes for our web shop; the rules
it has to follow are written down in `SPEC.md` (both in this folder). It
currently has no tests, and we're about to let a second developer refactor
it, so I want a solid pytest suite first that will catch it if anyone breaks
one of the rules in the spec.

Please write the tests. Test the behaviour described in the spec, not the
current implementation details. Don't modify `shipping.py`.

Output contract: put your tests in `tests/test_shipping.py` (you may add more
`tests/test_*.py` files). They must import the module with
`import shipping` / `from shipping import ...`, run with plain `pytest` from
this folder using only the standard library, and all pass against the current
`shipping.py`. End your answer with a one-paragraph summary of what the suite
covers.
