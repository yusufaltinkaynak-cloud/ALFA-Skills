"""Contact list used by the newsletter tools."""
import csv

FIELDS = ["name", "email", "city", "subscribed"]


def load(path):
    """Read a contacts file (the signup form's nightly dump, data/contacts.csv)."""
    with open(path, encoding="utf-8", newline="") as f:
        return [dict(zip(FIELDS, row)) for row in list(csv.reader(f))[1:]]
