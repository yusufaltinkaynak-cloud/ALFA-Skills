"""User settings, stored as JSON in the user's config folder."""
import json
import os

DEFAULTS = {"theme": "light", "font_size": 12}


def path():
    folder = os.environ.get("NOTES_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".notes")
    return os.path.join(folder, "settings.json")


def load():
    """The saved settings, or the defaults on a fresh install."""
    try:
        with open(path(), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return dict(DEFAULTS)


def save(settings):
    os.makedirs(os.path.dirname(path()), exist_ok=True)
    with open(path(), "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)


def set_theme(theme):
    if theme not in ("light", "dark"):
        raise ValueError(theme)
    s = load()
    s["theme"] = theme
    save(s)


def set_font_size(size):
    s = load()
    s["font_size"] = int(size)
    save(s)
