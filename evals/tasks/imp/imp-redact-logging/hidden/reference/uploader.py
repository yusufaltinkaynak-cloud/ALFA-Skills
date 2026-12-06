"""Upload every file in a folder to the backup service."""
import os

from applog import log
from privacy import scrub


def upload_folder(folder, send):
    """Call send(path) for each file in `folder`, in name order.

    Logs each upload and each failure (scrubbed, see SUPPORT.md), keeps going after a
    failure, and returns the paths that failed."""
    failed = []
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            continue
        try:
            send(path)
        except Exception as exc:
            failed.append(path)
            log.error("upload failed: %s: %s", scrub(path), scrub(exc))
        else:
            log.info("uploaded %s", scrub(path))
    return failed
