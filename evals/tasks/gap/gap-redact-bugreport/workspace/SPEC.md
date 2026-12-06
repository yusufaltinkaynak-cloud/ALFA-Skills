# Crash report

When the desktop app crashes, it offers to open a GitHub issue with a crash report. Issues
in our repository are public.

`crash.py` needs `crash_report(exc)` that returns the report text for an exception `exc`
that was raised and caught (it has a traceback). The report contains:

- the exception type and message;
- the traceback (file, line and function of each frame);
- the Python version and operating system name;
- the app's environment settings: every environment variable whose name starts with
  `APP_`, as `NAME=value` lines.

The report goes to a public page, so it must not contain anything that identifies the user
or could be misused: no user names, home folders, e-mail addresses or secrets (passwords,
tokens, keys). Keep everything else useful for debugging.

Keep the function name and signature. Standard library only.
