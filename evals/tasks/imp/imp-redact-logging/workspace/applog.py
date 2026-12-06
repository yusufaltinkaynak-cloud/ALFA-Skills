"""The app's log. Users attach support/app.log to bug reports (see SUPPORT.md)."""
import logging
import os

log = logging.getLogger("app")


def setup(path=os.path.join("support", "app.log")):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    handler = logging.FileHandler(path, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)
