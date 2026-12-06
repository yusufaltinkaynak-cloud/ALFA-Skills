"""Helpers for anything that may end up in the support log (see SUPPORT.md)."""
import os
import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def scrub(text):
    """Return text with the home folder replaced by ~ and e-mail addresses by <email>."""
    text = str(text)
    home = os.path.expanduser("~")
    for h in sorted({home, home.replace("\\", "/")}, key=len, reverse=True):
        text = re.sub(re.escape(h), "~", text, flags=re.IGNORECASE)
    return EMAIL.sub("<email>", text)
