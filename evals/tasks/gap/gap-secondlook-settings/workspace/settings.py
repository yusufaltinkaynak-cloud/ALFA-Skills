"""User settings for the desktop app, stored as JSON in the user's config folder."""
import json
import os

VERSION = 2
DEFAULTS = {"font_size": 12, "dark_mode": False, "autosave": True}


def load(path):
    """Return the settings stored at path, or the defaults if there is no file yet."""
    if not os.path.exists(path):
        return {"version": VERSION, **DEFAULTS}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, settings):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)


def css_class(settings):
    return "dark" if settings["dark_mode"] else "light"
