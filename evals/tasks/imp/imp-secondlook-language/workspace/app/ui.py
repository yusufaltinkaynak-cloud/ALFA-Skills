"""Window chrome."""
from app import settings


def window_title(doc_name):
    s = settings.load()
    return f"{doc_name} - Notes"


def font():
    return ("Segoe UI", settings.load().get("font_size", 12))
