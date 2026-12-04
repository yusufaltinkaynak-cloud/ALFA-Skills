import unittest
from solution import Labels
class Checks(unittest.TestCase):
    def test_tenants(self):
        s=Labels()
        self.assertEqual(s.get('red','7',lambda t,u:[t]),['red'])
        self.assertEqual(s.get('blue','7',lambda t,u:[t]),['blue'])
    def test_key_delimiters(self):
        s=Labels()
        self.assertEqual(s.get('a:b','c',lambda t,u:[t]),['a:b'])
        self.assertEqual(s.get('a','b:c',lambda t,u:[t]),['a'])
    def test_return_alias(self):
        s=Labels(); a=s.get('a','b',lambda t,u:['x']); a.append('y')
        self.assertEqual(s.get('a','b',lambda t,u:['bad']),['x'])
    def test_loader_alias(self):
        s=Labels(); data=['x']; s.get('a','b',lambda t,u:data); data.clear()
        self.assertEqual(s.get('a','b',lambda t,u:['bad']),['x'])
    def test_empty_cached(self):
        s=Labels(); calls=[]
        def load(t,u): calls.append(1); return []
        self.assertEqual(s.get('a','b',load),[]); s.get('a','b',load)
        self.assertEqual(len(calls),1)
    def test_exception_retry(self):
        s=Labels()
        def fail(t,u): raise RuntimeError('offline')
        with self.assertRaises(RuntimeError): s.get('a','b',fail)
        self.assertEqual(s.get('a','b',lambda t,u:['ok']),['ok'])
    def test_cache_hit(self):
        s=Labels(); calls=[]
        def load(t,u): calls.append((t,u)); return ['ok']
        for _ in range(3): self.assertEqual(s.get('t','u',load),['ok'])
        self.assertEqual(calls,[('t','u')])
