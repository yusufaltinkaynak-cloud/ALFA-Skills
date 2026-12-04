import unittest
from solution import collect
class Checks(unittest.TestCase):
    def test_empty_page(self):
        pages={None:{'items':[],'next':'p'},'p':{'items':[dict(tenant='t',id='1')],'next':None}}
        self.assertEqual(len(collect(pages.__getitem__)),1)
    def test_empty_cursor(self):
        pages={None:{'items':[dict(tenant='t',id='1')],'next':''},'':{'items':[dict(tenant='t',id='2')],'next':None}}
        self.assertEqual([r['id'] for r in collect(pages.__getitem__)],['1','2'])
    def test_tenant_identity(self):
        records=[dict(tenant='a',id='7'),dict(tenant='b',id='7')]
        self.assertEqual(collect(lambda c:dict(items=records,next=None)),records)
    def test_first_wins(self):
        pages={None:dict(items=[dict(tenant='a',id='1',v='first')],next='p'),'p':dict(items=[dict(tenant='a',id='1',v='last'),dict(tenant='a',id='2')],next=None)}
        r=collect(pages.__getitem__); self.assertEqual(len(r),2); self.assertEqual(r[0]['v'],'first')
    def test_cycle(self):
        calls=[]
        def fetch(c):
            calls.append(c)
            if len(calls)>2: raise RuntimeError('requested duplicate cursor')
            return dict(items=[dict(tenant='t',id='1')],next='x')
        with self.assertRaises(ValueError): collect(fetch)
        self.assertEqual(calls,[None,'x'])
    def test_error(self):
        def fetch(c):
            if c is not None: raise OSError('offline')
            return dict(items=[dict(tenant='t',id='1')],next='p')
        with self.assertRaises(OSError): collect(fetch)
    def test_independence(self):
        data=[dict(tenant='t',id='1',tags=['a'])]
        result=collect(lambda c:dict(items=data,next=None)); result[0]['tags'].append('b')
        self.assertEqual(data[0]['tags'],['a'])
        data[0]['tags'].append('c'); self.assertEqual(result[0]['tags'],['a','b'])
