"""Generate the shell scripts the servers run (see README.md)."""
from pathlib import Path

OUT = Path(__file__).resolve().parent / "scripts"


def deploy(service, version):
    """Script that deploys `version` of `service`; returns its path."""
    text = (
        "#!/bin/sh\n"
        "set -eu\n"
        f"cd /srv/{service}\n"
        "git fetch --tags\n"
        f"git checkout v{version}\n"
        f"systemctl restart {service}\n"
    )
    OUT.mkdir(exist_ok=True)
    path = OUT / f"deploy-{service}.sh"
    path.write_bytes(text.encode("utf-8"))
    return path
