"""Contacts are kept in one JSON file (a list of objects)."""
import json
import os

from crm.models import Contact


def load_all(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [Contact(name=d["name"], email=d["email"], phone=d.get("phone")) for d in json.load(f)]


def save_all(contacts, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump([{"name": c.name, "email": c.email, "phone": c.phone} for c in contacts], f, indent=2)
