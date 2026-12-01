# Vulnerability class checklist

| Class | CWE | What to check |
|-------|-----|---------------|
| SQL / NoSQL injection | CWE-89 / 943 | String-built queries; f-strings, `%`, `+` into `execute`; ORM `raw()` |
| OS command injection | CWE-78 | `shell=True`, `os.system`, `popen`, backticks, `exec` with user args |
| Code injection | CWE-94/95 | `eval`, `exec`, `Function()`, template engines rendering user templates |
| Path traversal | CWE-22 | User-controlled paths into `open`, `send_file`, `join`; check `..` and absolute paths; verify resolved path stays under base |
| Unsafe deserialisation | CWE-502 | `pickle.loads`, `yaml.load` (non-safe), `marshal`, Java/PHP unserialize on untrusted data |
| Missing authentication | CWE-306 | Endpoints that change state without login |
| Missing / broken authorisation (IDOR) | CWE-862 / 639 | Object fetched by id without checking owner/role |
| Hard-coded credentials | CWE-798 | Keys, tokens, passwords in code or committed config |
| Weak crypto / hashing | CWE-327 / 916 | MD5/SHA1 for passwords, no salt, ECB, home-made crypto |
| Insecure randomness | CWE-330 | `random` for tokens, reset codes, session ids |
| XSS | CWE-79 | Unescaped user data in HTML; `|safe`, `innerHTML`, `dangerouslySetInnerHTML` |
| SSRF | CWE-918 | Server fetching user-supplied URLs |
| Open redirect | CWE-601 | Redirect to user-supplied URL |
| CSRF | CWE-352 | State-changing requests without token / SameSite |
| Sensitive data exposure | CWE-200 / 532 | Secrets or PII in logs, errors, responses |
| Timing attacks | CWE-208 | `==` comparison of secrets; use constant-time compare |
| Resource exhaustion | CWE-400 | Unbounded uploads, loops, regex (ReDoS), no pagination |
| Mass assignment | CWE-915 | Binding request body directly to model fields (e.g. `is_admin`) |
| XXE | CWE-611 | XML parsers with external entities enabled |
