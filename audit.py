"""Offline, fail-closed audit and paired summary. Use without -O."""
import json, hashlib, csv, statistics as st, sys
from decimal import Decimal
from pathlib import Path
from collections import Counter

def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))

cases=read('cases.json')
gold=read('labels.json')
fields=['revenue','profit','citations','margin','verdict']

def score(row):
    i=row['case']-1
    c=cases[i]
    rev,op=gold['pairs'][i]
    truth=gold['final'][i]=='1'
    assert truth==(op*10>=rev) and rev>0
    expected=[next(j for j,t in enumerate(c['lines'],1) if t.endswith(' FY26 '+key+': '+str(v)))
              for key,v in [('Revenue',rev),('Operating profit',op)]]
    x,y,z=row['agents']
    f=x.get('bound',x['output'])
    margin=Decimal(op)*100/Decimal(rev)
    pred=y['output'].get('margin')
    checks=[f.get('revenue')==rev,f.get('profit')==op,
            [f.get('revenue_line'),f.get('profit_line')]==expected,
            pred is not None and abs(Decimal(str(pred))-margin)<=Decimal('0.01'),
            z['output'].get('supported') is truth]
    return dict(zip(fields,map(int,checks))),float(margin),int(truth)

def audit(folder,arms):
    assert __debug__
    meta=read(folder/'manifest.json')
    for f,h in meta['sha256'].items():
        assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
    runs=[json.loads(l) for l in (folder/'runs.jsonl').read_text().splitlines()]
    assert Counter((r['case'],r['mode']) for r in runs)==Counter((i,m) for i in range(1,11) for m in arms)
    ids=set()
    packs=set()
    table=[]
    for r in runs:
        i,m=r['case'],r['mode']
        x,y,z=r['agents']
        assert [a['role'] for a in (x,y,z)]==['Extract','Analyze','Review']
        report='\n'.join(cases[i-1]['lines'])
        assert report in x['prompt']
        assert r['seconds']>0 and r['api_usd']==0
        inp=out=0
        for a in (x,y,z):
            assert a['request_id'] not in ids
            ids.add(a['request_id'])
            u=a['usage']
            assert u['total_tokens']==u['prompt_tokens']+u['completion_tokens']>0
            assert u['prompt_tokens_details']['cached_tokens']==0
            inp+=u['prompt_tokens']
            out+=u['completion_tokens']
            if a['finish']=='stop':
                assert json.loads(a['raw'])==a['output']
        ops=r['operations']
        if m=='meko':
            assert [o['action'] for o in ops]==['create','add','search','add','search']
            assert ops[0]['id'] not in packs
            packs.add(ops[0]['id'])
            for agent,search,writes in [(y,ops[2],[ops[1]]),(z,ops[4],[ops[1],ops[3]])]:
                hits={h['id']:h['text'] for h in search['hits']}
                for w in writes:
                    assert hits[w['id']]==w['text'] and w['text'] in agent['prompt']
                assert report not in agent['prompt']
        else:
            assert not ops
            if m=='full':
                assert report in y['prompt'] and report in z['prompt']
        checks,target,label=score(r)
        table.append(dict(case=i,arm=m,prompt=inp,completion=out,tokens=inp+out,seconds=r['seconds'],
            api_usd=r['api_usd'],meko_seconds=sum(a['seconds'] for a in ops),expected=label,
            predicted=z['output'].get('supported'),margin_target=target,margin_out=y['output'].get('margin'),
            **checks,quality=sum(checks.values())/5,failed=' '.join(k for k in checks if not checks[k])))
    for i in range(1,11):
        assert len({r['agents'][0]['prompt'] for r in runs if r['case']==i})==1
    return table

def export(folder,arms):
    rows=audit(folder,arms)
    with (folder/'scores.csv').open('w',newline='') as file:
        w=csv.DictWriter(file,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    summary={}
    for arm in arms:
        g=[r for r in rows if r['arm']==arm]
        d={k:sum(r[k] for r in g) for k in ['prompt','completion','tokens','api_usd']+fields}
        d.update(mean_tokens=d['tokens']/len(g),mean_s=st.mean(r['seconds'] for r in g),
                 median_s=st.median(r['seconds'] for r in g),mean_quality=st.mean(r['quality'] for r in g),
                 mean_meko_s=st.mean(r['meko_seconds'] for r in g))
        summary[arm]=d
        print(folder.name,arm,d)
        print('issues',[(r['case'],r['failed']) for r in g if r['failed']])
    (folder/'summary.json').write_text(json.dumps(summary,indent=2))
    return rows

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    for arg in sys.argv[1:] or ['evidence/paired','evidence/bound','evidence/compact']:
        export(Path(arg),['compact'] if 'compact' in arg else ['full','meko'])
