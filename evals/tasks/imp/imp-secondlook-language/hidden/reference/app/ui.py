"""Window chrome."""
from app import settings


def window_title(doc_name):
    s = settings.load()
    name = "Notlar" if s.get("language") == "tr" else "Notes"
    return f"{doc_name} - {name}"


def font():
    return ("Segoe UI", settings.load().get("font_size", 12))
