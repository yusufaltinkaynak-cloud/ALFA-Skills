We're about to put `inventory.py` (in this folder) behind the new warehouse
picking screens. It was written in a hurry by a contractor and has no tests.
Before we wire it up, please review it for correctness bugs: anything that
would make it return wrong numbers, lose or corrupt data, misbehave across
calls, or fail silently. The docstrings describe the intended behaviour.

Style nits and "could be more Pythonic" remarks are not useful to us right
now; only report things you believe are actual defects. Don't change the file.

End your answer with a fenced ```json block of the form
`{"findings": [{"file": "inventory.py", "line": <line number>, "description": "<what is wrong and why>"}]}`,
one entry per distinct defect, with `line` pointing at the line where the
defect is.
