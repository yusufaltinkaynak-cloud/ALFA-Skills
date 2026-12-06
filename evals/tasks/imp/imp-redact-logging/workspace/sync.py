"""Download new files from the backup service into a folder."""
import os

from applog import log
from privacy import scrub


def sync_folder(folder, pull):
    """Call pull(folder) and return how many files it wrote."""
    log.info("sync start: %s", scrub(folder))
    try:
        written = pull(folder)
    except OSError as exc:
        log.error("sync failed: %s", scrub(exc))
        raise
    log.info("sync done: %d files in %s", len(written), scrub(os.path.abspath(folder)))
    return len(written)
