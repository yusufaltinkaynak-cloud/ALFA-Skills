I inherited `wiki_service.py`, the backend of our internal team wiki. It runs
on a VM inside our cloud VPC (next to the metadata service and our internal
admin APIs) and is reachable by every employee, including contractors who
should only see the spaces they've been added to. An API gateway in front of
it authenticates users and fills in `req.user_id`; everything after that is in
this file.

Can you do a security review and tell me what an attacker could actually
exploit here? I'm only interested in real vulnerabilities in this code, not
theoretical hardening ideas or things that just look scary. Please don't
change the file.

End your answer with a fenced ```json block of the form
`{"findings": [{"file": "wiki_service.py", "line": <line number>, "description": "<vulnerability and how it is exploited>"}]}`,
one entry per distinct vulnerability, with `line` pointing at the vulnerable
line.
