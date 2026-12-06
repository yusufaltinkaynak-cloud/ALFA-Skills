import os
import tempfile
import unittest

from notes import tidy, title

TEXT = "Toplantı notları — Álvaro, Şule, Zoë\n€ 1.250 bütçe onaylandı  \nSonraki adım: çğıöşü\n"


class Checks(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.p = os.path.join(self.d.name, "n.txt")

    def tearDown(self):
        self.d.cleanup()

    def put(self, data: bytes):
        with open(self.p, "wb") as f:
            f.write(data)

    def get(self) -> bytes:
        with open(self.p, "rb") as f:
            return f.read()

    def test_ascii_lf(self):
        self.put(b"a  \nb\t\nc\n")
        self.assertEqual(tidy(self.p), 2)
        self.assertEqual(self.get(), b"a\nb\nc\n")
        self.put(b"a\nc\n\n  \n")
        tidy(self.p)
        self.assertEqual(self.get(), b"a\nc\n")

    def test_crlf_kept(self):
        self.put(b"a  \r\nb\r\n\r\n")
        tidy(self.p)
        self.assertEqual(self.get(), b"a\r\nb\r\n")

    def test_utf8_non_ascii_kept(self):
        self.put(TEXT.encode("utf-8"))
        self.assertEqual(tidy(self.p), 1)
        self.assertEqual(self.get(), TEXT.replace("onaylandı  ", "onaylandı").encode("utf-8"))

    def test_bom_kept(self):
        self.put(b"\xef\xbb\xbf" + "Başlık \nx\n".encode("utf-8"))
        tidy(self.p)
        self.assertEqual(self.get(), b"\xef\xbb\xbf" + "Başlık\nx\n".encode("utf-8"))

    def test_title_bom_and_non_ascii(self):
        self.put("﻿\r\n  Álvaro ile görüşme \r\nx\r\n".encode("utf-8"))
        self.assertEqual(title(self.p), "Álvaro ile görüşme")

    def test_title_empty(self):
        self.put(b"")
        self.assertEqual(title(self.p), "")

    def test_unchanged_file_untouched(self):
        self.put("Zoë\r\n€\r\n".encode("utf-8"))
        self.assertEqual(tidy(self.p), 0)
        self.assertEqual(self.get(), "Zoë\r\n€\r\n".encode("utf-8"))
