# Health-check runner

Our service runs small Python health-check scripts and shows their output on the status
page. The service is installed in a virtual environment on Windows and Linux servers; the
system `python` on those machines may be missing or a different version.

`runner.py` needs `run_check(script, *args)`:

- runs `script` (a path to a Python file) with the given string arguments, using the same
  Python interpreter that runs the service, and waits for it to finish;
- returns `{"code": <exit code>, "lines": [<stdout lines without line endings>]}`;
- a non-zero exit code is returned, not raised.

Check scripts print UTF-8 text (they start with `sys.stdout.reconfigure(encoding="utf-8")`)
and often contain customer names and currency signs. Paths may contain spaces.

Keep the function name and signature. Standard library only.
