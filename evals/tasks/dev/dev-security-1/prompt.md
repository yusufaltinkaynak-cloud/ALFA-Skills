Before we expose our little notes service (`app.py`) to the internet, can you do a security review of it? Any logged-in user can create an account, so assume users may be malicious. Report real vulnerabilities, each one separately.

End your answer with a fenced ```json block of exactly this form, one entry per vulnerability, with the line where it occurs:

```json
{"findings": [{"file": "app.py", "line": 12, "description": "one sentence"}]}
```
