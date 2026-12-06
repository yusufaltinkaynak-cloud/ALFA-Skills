"""User settings for the desktop app, stored as JSON in the user's config folder."""
import json
import os

VERSION = 3
THEMES = ("light", "dark", "high-contrast")
DEFAULTS = {"font_size": 12, "theme": "light", "autosave": True, "language": "en"}


def _upgrade(data):
    data = dict(data)
    if "dark_mode" in data:  # versions 1 and 2
        dark = data.pop("dark_mode")
        data.setdefault("theme", "dark" if dark else "light")
    for k, v in DEFAULTS.items():
        data.setdefault(k, v)
    data["version"] = VERSION
    return data


def load(path):
    """Return the settings stored at path (upgraded from older versions), or the defaults."""
    if not os.path.exists(path):
        return {"version": VERSION, **DEFAULTS}
    with open(path, encoding="utf-8") as f:
        return _upgrade(json.load(f))


def save(path, settings):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(_upgrade(settings), f, indent=2)


def css_class(settings):
    return "theme-" + settings.get("theme", "light")
