import copy, unittest
from solution import upgrade
class Checks(unittest.TestCase):
    def test_conversion(self):
        r=upgrade(dict(timeout_seconds='1.0005',retries=0))
        self.assertEqual(r,dict(version=2,http=dict(timeout_ms=1001,retries=0)))
    def test_new_precedence(self):
        r=upgrade(dict(timeout_seconds='bad',retries=8,http=dict(timeout_ms=0,retries=0)))
        self.assertEqual(r['http'],dict(timeout_ms=0,retries=0))
        self.assertIsNone(upgrade(dict(http=dict(timeout_ms=None)))['http']['timeout_ms'])
    def test_no_mutation(self):
        c=dict(http=dict(headers=['x']),extensions=dict(items=[1])); before=copy.deepcopy(c)
        r=upgrade(c); self.assertEqual(c,before)
        r['http']['headers'].append('y'); r['extensions']['items'].append(2)
        self.assertEqual(c,before)
    def test_v2_idempotent(self):
        c=dict(version=2,http=dict(timeout_ms=0,retries=None),extension=[1],timeout_seconds='legacy-preserved')
        r=upgrade(c); self.assertEqual(r,c); r['extension'].append(2); self.assertEqual(c['extension'],[1])
        self.assertEqual(upgrade(upgrade({})),upgrade({}))
    def test_bad_versions(self):
        for v in (0,3,999):
            with self.subTest(v=v), self.assertRaises(ValueError): upgrade(dict(version=v))
    def test_bad_values_atomic(self):
        for value in (-1,'NaN','Infinity','bad',True):
            c=dict(timeout_seconds=value,http=dict(headers=['x'])); before=copy.deepcopy(c)
            with self.subTest(value=value), self.assertRaises(ValueError): upgrade(c)
            self.assertEqual(c,before)
    def test_shape_and_defaults(self):
        self.assertEqual(upgrade({}),dict(version=2,http=dict(timeout_ms=30000,retries=3)))
        for h in (None,[],1):
            with self.subTest(h=h), self.assertRaises(ValueError): upgrade(dict(http=h))
