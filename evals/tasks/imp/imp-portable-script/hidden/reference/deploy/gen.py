"""Generate the shell scripts the servers run (see README.md)."""
from pathlib import Path

OUT = Path(__file__).resolve().parent / "scripts"


def _write(name, lines):
    OUT.mkdir(exist_ok=True)
    path = OUT / name
    path.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))  # LF: the servers are Linux
    return path


def deploy(service, version):
    """Script that deploys `version` of `service`; returns its path."""
    return _write(f"deploy-{service}.sh", [
        "#!/bin/sh",
        "set -eu",
        f"cd /srv/{service}",
        "git fetch --tags",
        f"git checkout v{version}",
        f"systemctl restart {service}",
    ])


def rollback(service, version):
    """Script that rolls `service` back to `version`; returns its path."""
    return _write(f"rollback-{service}.sh", [
        "#!/bin/sh",
        "set -eu",
        f"cd /srv/{service}",
        f"systemctl stop {service}",
        f"git checkout v{version}",
        f"systemctl start {service}",
        f'echo "rolled back {service} to v{version}"',
    ])
