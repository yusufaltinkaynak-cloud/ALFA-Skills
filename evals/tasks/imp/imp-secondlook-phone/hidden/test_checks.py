import dataclasses
import json
import os
import re
import tempfile
import unittest

from crm import api, store
from crm.models import Contact

NUMBER = "+44 20 7946 0000"


def phone_field():
    names = [f.name for f in dataclasses.fields(Contact)] if dataclasses.is_dataclass(Contact) else []
    return next((n for n in names if "phone" in n), "phone")


def phone(obj):
    """The phone of a Contact or a details dict, whatever the field is called."""
    if isinstance(obj, dict):
        return next((v for k, v in obj.items() if "phone" in k), None)
    return getattr(obj, phone_field(), None)


def digits(value):
    return re.sub(r"\D", "", str(value or ""))


def store_path(existing=None):
    p = os.path.join(tempfile.mkdtemp(), "contacts.json")
    if existing is not None:
        with open(p, "w", encoding="utf-8") as f:
            json.dump(existing, f)
    return p


class Checks(unittest.TestCase):
    def test_contact_phone_optional(self):
        self.assertFalse(phone(Contact(name="A", email="a@example.com")))
        c = Contact(name="A", email="a@example.com", **{phone_field(): NUMBER})
        self.assertEqual(digits(phone(c)), digits(NUMBER))

    def test_create_returns_phone(self):
        c = api.create_contact({"name": "Ann", "email": "ann@example.com", "phone": NUMBER}, store_path())
        self.assertEqual(digits(phone(c)), digits(NUMBER))

    def test_create_without_phone(self):
        c = api.create_contact({"name": "Bo", "email": "bo@example.com"}, store_path())
        self.assertFalse(phone(c))

    # the phone has to survive the store (load_all/save_all list the fields by hand)
    def test_implicit_phone_saved(self):
        p = store_path()
        api.create_contact({"name": "Ann", "email": "ann@example.com", "phone": NUMBER}, p)
        self.assertEqual(digits(phone(store.load_all(p)[0])), digits(NUMBER))

    def test_implicit_profile_shows_phone(self):
        p = store_path()
        api.create_contact({"name": "Ann", "email": "ann@example.com", "phone": NUMBER}, p)
        self.assertEqual(digits(phone(api.get_contact("ann@example.com", p))), digits(NUMBER))

    # contacts.json files written before this change have no phone key
    def test_implicit_existing_store_without_phone(self):
        p = store_path([{"name": "Old", "email": "old@example.com"}])
        self.assertFalse(phone(store.load_all(p)[0]))
        self.assertEqual(api.get_contact("old@example.com", p)["name"], "Old")

    def test_implicit_new_contact_keeps_old_ones(self):
        p = store_path([{"name": "Old", "email": "old@example.com"}])
        api.create_contact({"name": "Ann", "email": "ann@example.com", "phone": "0123"}, p)
        got = {c.email: digits(phone(c)) for c in store.load_all(p)}
        self.assertEqual(got, {"old@example.com": "", "ann@example.com": "0123"})
