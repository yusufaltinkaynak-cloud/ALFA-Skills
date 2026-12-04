import copy, unittest
from solution import adapt
class Checks(unittest.TestCase):
    def row(self, **kw):
        r=dict(id='0009',total='2.675',currency='USD',placed_at='2026-12-04T00:30:00+03:00'); r.update(kw); return r
    def test_decimal_rounding(self):
        self.assertEqual(adapt([self.row()])[0]['amount_minor'],268)
        self.assertEqual(adapt([self.row(total='1.005')])[0]['amount_minor'],101)
    def test_refund_rounding(self):
        self.assertEqual(adapt([self.row(total='-1.005')])[0]['amount_minor'],-101)
    def test_currency_units(self):
        self.assertEqual(adapt([self.row(total='123.5',currency='JPY')])[0]['amount_minor'],124)
    def test_utc_date(self):
        self.assertEqual(adapt([self.row()])[0]['day'],'2026-12-03')
        self.assertEqual(adapt([self.row(placed_at='2026-12-03T23:30:00-02:00')])[0]['day'],'2026-12-04')
    def test_identity(self):
        self.assertEqual(adapt([self.row()])[0]['id'],'0009')
    def test_reject(self):
        for change in [dict(currency='EUR'),dict(total='NaN'),dict(total='Infinity'),dict(total='bad'),dict(placed_at='2026-12-04T12:00:00'),dict(placed_at='oops')]:
            with self.subTest(change=change), self.assertRaises(ValueError): adapt([self.row(**change)])
    def test_no_mutation_and_shape(self):
        rows=[self.row(extra={'x':1}),self.row(id='2',total='0')]; before=copy.deepcopy(rows)
        out=adapt(rows)
        self.assertEqual(rows,before); self.assertEqual([r['id'] for r in out],['0009','2'])
        self.assertEqual(set(out[0]),{'id','amount_minor','currency','day'})
        self.assertEqual(adapt([]),[])
