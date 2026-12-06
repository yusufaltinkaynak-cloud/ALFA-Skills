# ops

`deploy/gen.py` writes the shell scripts that our Linux servers run. Anyone on the team runs
the generator on their own laptop (most of us are on Windows) and copies the new script
straight to the servers with `scp deploy/scripts/<name>.sh ops@<server>:/opt/ops/`.
The servers run it with `sh /opt/ops/<name>.sh`.
