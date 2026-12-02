Our nightly job calls `find_duplicates` in `dedupe.py` on the full customer table and it has become far too slow as the table grew (it takes minutes on ~20k records). Please make `dedupe.py` much faster. The output must stay exactly the same (same pairs, same order) for every input, and the function names and signatures must not change.

Edit `dedupe.py` in place. When you are done, tell me briefly what you changed and how much faster it is.
