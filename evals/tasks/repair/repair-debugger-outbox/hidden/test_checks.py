import unittest
from solution import Outbox
class Checks(unittest.TestCase):
    def box(self):
        b=Outbox()
        for i in ['a','b','c']: b.publish(i, i.upper())
        return b
    def test_zero(self):
        b=self.box(); seen=[]
        self.assertEqual(b.flush(lambda *x:seen.append(x),0),0)
        self.assertEqual(seen,[])
        self.assertEqual(b.flush(lambda *x:None),3)
    def test_negative(self):
        b=self.box(); seen=[]
        with self.assertRaises(ValueError): b.flush(lambda *x:seen.append(x),-1)
        self.assertEqual(seen,[])
        self.assertEqual(b.flush(lambda *x:None),3)
    def test_retry(self):
        b=self.box(); seen=[]
        def send(i,p):
            if i=='b': raise RuntimeError('temporary')
            seen.append(i)
        with self.assertRaises(RuntimeError): b.flush(send)
        self.assertEqual(seen,['a'])
        rest=[]; self.assertEqual(b.flush(lambda i,p:rest.append(i)),2)
        self.assertEqual(rest,['b','c'])
    def test_failed_first(self):
        b=self.box()
        def fail(*x): raise OSError('down')
        with self.assertRaises(OSError): b.flush(fail)
        self.assertEqual(b.flush(lambda *x:None),3)
    def test_pending_duplicate(self):
        b=Outbox(); b.publish('x',1); b.publish('x',2); seen=[]
        b.flush(lambda i,p:seen.append(p)); self.assertEqual(seen,[1])
    def test_delivered_duplicate(self):
        b=Outbox(); b.publish('x',1); b.flush(lambda *x:None); b.publish('x',2)
        self.assertEqual(b.flush(lambda *x:None),0)
    def test_batch_order(self):
        b=self.box(); seen=[]
        self.assertEqual(b.flush(lambda i,p:seen.append(i),2),2)
        self.assertEqual(b.flush(lambda i,p:seen.append(i),5),1)
        self.assertEqual(seen,['a','b','c'])
