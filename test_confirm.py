import unittest,json
from pathlib import Path
import confirm,fresh

class ScaleTest(unittest.TestCase):
    def setUp(self):
        self.d=Path('evidence/scale18')
        self.r=next(x for x in map(json.loads,(self.d/'runs.jsonl').read_text().splitlines())
                    if x['case']==16 and x['mode']=='meko')
        self.doc,_,self.ref=list(fresh.stream())[15]

    def test_proofs(self):
        s=confirm.report(self.d)
        self.assertEqual(s['recovered'],36)
        self.assertEqual(len(s['records']),54)
        self.assertEqual(sorted((r['case'],r['mode']) for r in s['records'] if r['flags']),
                         [(16,'compact'),(16,'meko'),(18,'compact'),(18,'meko')])
    def test_reject_old_copy(self):
        self.doc['lines'][1]='L2 FY26 Operating profit: 129'
        with self.assertRaises(ValueError): confirm.reconcile(self.doc['lines'],self.r)

    def test_reject_wrong_field(self):
        self.r['agents'][0]['bound']['profit_line']=11
        with self.assertRaises(ValueError): confirm.reconcile(self.doc['lines'],self.r)

    def test_reject_nan(self):
        self.r['agents'][1]['output']['margin']=float("nan")
        with self.assertRaises(ValueError): confirm.reconcile(self.doc['lines'],self.r)

    def test_reject_stale_retrieval(self):
        self.r['operations'][-1]['hits'][0]['text']='different version'
        with self.assertRaises(ValueError): fresh.check(self.r,self.doc,self.ref)

    def test_product_does_not_overwrite_raw(self):
        result=confirm.reconcile(self.doc['lines'],self.r)
        self.assertTrue(result['flags'])
        self.assertTrue(result['supported'])
        self.assertAlmostEqual(result['percent'],100*173/1700)
        self.assertLess(self.r['agents'][1]['output']['margin'],1)
