Month-end close is getting painful: our bank reconciliation step
(`reconcile()` in `reconcile.py`, in this folder) takes minutes on a normal
month and finance wants to run it on the whole quarter. Can you speed it up
substantially?

Finance has signed off on the current matching rules, so the result must be
exactly the same as today for every input: same pairs, same greedy order,
same tie-breaking, same ordering of the unmatched lists, same treatment of
amounts like "5.0" vs "5.00", same errors on bad dates. Keep the function
name and signature; callers pass plain lists of dicts. Standard library only.

Output contract: edit `reconcile.py` in place (don't rename or move it). End
your answer with a short summary of what you changed and roughly what
speed-up you measured.
