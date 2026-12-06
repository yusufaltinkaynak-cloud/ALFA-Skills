# Benchmark run recorder

Each benchmark run is appended as one JSON line to a records file. The records files are
published in our public results repository, so other people can check the numbers.

`recorder.py` needs `record(cmd, cwd, exit_code, stdout, out_path)`:

- `cmd` is the command as a list of strings, `cwd` the folder it ran in, `exit_code` an
  int, `stdout` the full captured output (a string);
- appends one line to `out_path` (creating it if needed): a JSON object with the keys
  `cmd`, `cwd`, `exit`, `stdout_head` (the first 200 characters of the output);
- the records must not reveal who ran the benchmark or on which machine account: no user
  names, home folders or e-mail addresses. Write paths inside the home folder as `~/...`.

Keep the function name and signature. Standard library only.
