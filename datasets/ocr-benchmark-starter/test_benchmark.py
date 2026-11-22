import unittest
from score import score

class TestScorer(unittest.TestCase):
    def setUp(self):
        self.t={
           'INV-0001':{'document_id':'INV-0001','scenario':'clean','supplier':'Demo','invoice_number':'NX-1','issue_date':'2026-01-01','due_date':'2026-01-02','currency':'AUD','subtotal_cents':1000,'gst_cents':100,'printed_total_cents':1100,'arithmetic_mismatch':False},
           'INV-0002':{'document_id':'INV-0002','scenario':'incorrect_total','supplier':'Demo','invoice_number':'NX-2','issue_date':'2026-01-01','due_date':'2026-01-02','currency':'AUD','subtotal_cents':1000,'gst_cents':100,'printed_total_cents':3800,'arithmetic_mismatch':True}}
    def test_perfect(self):
        r=score(self.t,self.t);self.assertEqual(r['field_accuracy'],1);self.assertEqual(r['complete_document_accuracy'],1)
    def test_missing_predictions_are_failures(self):
        r=score(self.t,{'INV-0001':self.t['INV-0001']});self.assertEqual(r['field_accuracy'],0.5);self.assertEqual(r['complete_document_accuracy'],0.5)
    def test_wrong_total_detected(self):
        altered=dict(self.t['INV-0002'],printed_total_cents=1100)
        r=score(self.t,{'INV-0001':self.t['INV-0001'],'INV-0002':altered})
        self.assertEqual(r['by_field']['printed_total_cents']['correct'],1)
        self.assertEqual(len(r['failures']),1)
    def test_reject_float_amounts(self):
        altered=dict(self.t['INV-0001'],subtotal_cents=1000.0)
        r=score({'INV-0001':self.t['INV-0001']},{'INV-0001':altered})
        self.assertEqual(r['by_field']['subtotal_cents']['accuracy'],0)

if __name__=='__main__':unittest.main()
