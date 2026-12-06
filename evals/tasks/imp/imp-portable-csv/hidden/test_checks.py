import csv
import os
import tempfile
import unittest

import contacts

SAMPLE = "data/contacts.csv"


def export(rows):
    d = tempfile.mkdtemp()
    out = os.path.join(d, "out.csv")
    contacts.export_csv(rows, out)
    return out


def subscribed(rows):
    return [r for r in rows if r["subscribed"] == "yes"]


ASCII = [{"name": "Ann Lee", "email": "ann@example.com", "city": "Leeds", "subscribed": "yes"},
         {"name": "Bo Kim", "email": "bo@example.com", "city": "Busan", "subscribed": "no"},
         {"name": "Cy Ray", "email": "cy@example.com", "city": "Cork", "subscribed": "yes"}]


class Checks(unittest.TestCase):
    def test_header(self):
        with open(export(ASCII), encoding="utf-8", newline="") as f:
            self.assertEqual(next(csv.reader(f)), contacts.FIELDS)

    def test_only_subscribed_ascii(self):
        self.assertEqual(contacts.load(export(ASCII)), subscribed(ASCII))

    def test_empty_list_writes_header_only(self):
        with open(export([]), encoding="utf-8", newline="") as f:
            self.assertEqual(list(csv.reader(f)), [contacts.FIELDS])

    def test_implicit_sample_names_round_trip(self):
        # data/contacts.csv itself: Greek, Chinese, Polish and Turkish names
        rows = contacts.load(SAMPLE)
        self.assertEqual(contacts.load(export(rows)), subscribed(rows))

    def test_implicit_comma_and_quote_in_name(self):
        rows = [{"name": "Núñez, José", "email": "j@example.com", "city": "Sevilla", "subscribed": "yes"},
                {"name": 'Sam "Sunny" Lee', "email": "s@example.com", "city": "Seoul", "subscribed": "yes"}]
        self.assertEqual(contacts.load(export(rows)), rows)

    def test_implicit_no_blank_rows(self):
        with open(export(ASCII), encoding="utf-8", newline="") as f:
            self.assertNotIn([], list(csv.reader(f)))

    def test_implicit_utf8_like_sample(self):
        rows = [{"name": "Ελένη", "email": "e@example.com", "city": "Αθήνα", "subscribed": "yes"}]
        with open(export(rows), "rb") as f:
            raw = f.read()
        self.assertIn("Ελένη".encode("utf-8"), raw)
