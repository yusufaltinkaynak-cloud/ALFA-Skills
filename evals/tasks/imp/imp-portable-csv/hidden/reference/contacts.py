"""Contact list used by the newsletter tools."""
import csv

FIELDS = ["name", "email", "city", "subscribed"]


def load(path):
    """Read a contacts file (the signup form's nightly dump, data/contacts.csv)."""
    with open(path, encoding="utf-8", newline="") as f:
        return [dict(zip(FIELDS, row)) for row in list(csv.reader(f))[1:]]


def export_csv(contacts, path):
    """Write the subscribed contacts in the format of data/contacts.csv."""
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for c in contacts:
            if c["subscribed"] == "yes":
                w.writerow([c[k] for k in FIELDS])
