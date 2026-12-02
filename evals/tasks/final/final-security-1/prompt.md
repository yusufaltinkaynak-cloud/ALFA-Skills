A customer's security team is asking for a review of our invoicing portal
before they sign. `app.py` in this folder is the whole web layer (templates
and the config file are not included; templates use Flask's default
autoescaping). The app is multi-tenant: an agency must never be able to see or
change another agency's data, and a normal member must not be able to give
themselves admin rights.

Please do a security review of `app.py` and list the real, exploitable
vulnerabilities. For each one, say briefly how an attacker would exploit it.
We get a lot of scanner noise, so please don't report things that only look
dangerous but are actually safe in this code. Don't modify the file.

End your answer with a fenced ```json block of the form
`{"findings": [{"file": "app.py", "line": <line number>, "description": "<vulnerability and how it is exploited>"}]}`,
one entry per distinct vulnerability, with `line` pointing at the vulnerable
line.
