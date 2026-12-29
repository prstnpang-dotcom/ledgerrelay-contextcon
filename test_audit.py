import json, unittest, tempfile
from pathlib import Path
from audit import audit, score, cases
from html.parser import HTMLParser
from collections import Counter

class Check(unittest.TestCase):
    def setUp(self):
        self.path=Path('evidence/bound')
        self.rows=list(map(json.loads,(self.path/'runs.jsonl').read_text().splitlines()))

    def reject(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/'manifest.json').write_bytes((self.path/'manifest.json').read_bytes())
            (p/'runs.jsonl').write_text('\n'.join(map(json.dumps,self.rows)))
            with self.assertRaises(AssertionError):
                audit(p,['full','meko'])

    def test_missing_pair(self):
        self.rows.pop()
        self.reject()

    def test_inflated_usage(self):
        self.rows[0]['agents'][0]['usage']['total_tokens']+=1
        self.reject()

    def test_changed_memory(self):
        self.rows[0]['operations'][2]['hits'][0]['text']='wrong'
        self.reject()

    def test_threshold(self):
        for i in [3,7,10]:
            r=next(x for x in self.rows if x['case']==i and x['mode']=='meko')
            self.assertEqual(score(r)[2],int(i!=10))
            r['agents'][2]['output']['supported']=i==10
            self.assertEqual(score(r)[0]['verdict'],0)

    def test_binding_and_restart(self):
        checks=json.loads((self.path/'restart.json').read_text())['checks']
        self.assertEqual(len(checks),10)
        for r in self.rows:
            a=r['agents'][0]
            for key in ('revenue','profit'):
                line=cases[r['case']-1]['lines'][a['output'][key+'_line']-1]
                self.assertEqual(a['bound'][key],int(line.split()[-1]))
            if r['mode']=='meko':
                proof=checks[r['case']-1]
                self.assertEqual(proof['pack'],r['operations'][0]['id'])
                self.assertEqual(set(proof['verified']),{r['operations'][k]['id'] for k in [1,3]})

    def test_compact_control(self):
        comp=list(map(json.loads,Path('evidence/compact/runs.jsonl').read_text().splitlines()))
        for c in comp:
            r=next(x for x in self.rows if x['case']==c['case'] and x['mode']=='meko')
            for a,b in zip(c['agents'],r['agents']):
                self.assertEqual(a['prompt'],b['prompt'])
                self.assertEqual(a['usage'],b['usage'])

    def test_dashboard(self):
        tags=Counter()
        class Reader(HTMLParser):
            def handle_starttag(self,tag,attrs):
                tags[tag]+=1
                if tag=='a':
                    assert Path(dict(attrs)['href']).is_file()
        Reader().feed(Path('dashboard.html').read_text(encoding='utf8'))
        self.assertEqual(tags['details'],10)
        self.assertEqual(tags['tr'],4)

if __name__=='__main__':
    unittest.main()
