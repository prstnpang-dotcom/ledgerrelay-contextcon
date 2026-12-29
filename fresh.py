"""Paired scaling experiment, independent of the archived ten examples."""
import argparse, hashlib, itertools, json, random, statistics, time
from pathlib import Path
from collections import Counter
from decimal import Decimal
import bound, meko

ARMS = ('full','compact','meko')
SIZES = (12,24,48)
def stream():
    rng = random.Random(20261229)
    for g, n in enumerate(SIZES):
        for j, order in enumerate(itertools.permutations(ARMS)):
            i = 6*g+j+1
            rev = 100*(i+1)
            op = rev//10 + (0,1,-1,0,-4,3)[(j+g)%6]
            facts = [('FY26 Revenue',rev), ('FY26 Operating profit',op),
                     ('FY25 Revenue',rev+40),('FY25 Operating profit',op-2),
                     ('FY26 Adjusted operating profit',op+7),('FY26 Gross profit',rev//3)]
            for x in range(n-6):
                facts.append(('FY26 Region %02d inventory' % (x+1),rng.randrange(5,180)))
            rng.shuffle(facts)
            yield dict(id=i,name=f'Ember {i:02}',lines=[f'L{k} {key}: {value}' for k,(key,value) in enumerate(facts,1)]), order, (rev,op)

def launch(d):
    version=meko.check()
    d.mkdir(parents=True,exist_ok=False)
    with (d/'runs.jsonl').open('x',encoding='utf8') as out:
        for c,arms,_ in stream():
            for arm in arms:
                r=bound.run(c,arm)
                print(json.dumps(r), file=out, flush=True)
                print(c['id'],arm,round(r['seconds'],2),flush=True)
    files=['fresh.py','fresh.md','bound.py','ledger.py','meko.py',str(d/'runs.jsonl')]
    (d/'record.json').write_text(json.dumps(dict(meko=version,sha256={k:bound.digest(k) for k in files}),indent=2))

def check(r,c,ref):
    a,b,z=r['agents']
    if [x['role'] for x in (a,b,z)]!=['Extract','Analyze','Review'] or r['seconds']<=0:
        raise ValueError('incomplete case')
    full='\n'.join(c['lines'])
    if full not in a['prompt'] or (r['mode']=='full') != (full in b['prompt'] and full in z['prompt']):
        raise ValueError('bad context')
    ops=r['operations']
    if r['mode']=='meko':
        if [o['action'] for o in ops]!=['create','add','search','add','search']:
            raise ValueError('missing operations')
        for agent,search,keys in [(b,2,[1]),(z,4,[1,3])]:
            hits={h['id']:h['text'] for h in ops[search]['hits']}
            for k in keys:
                w=ops[k]
                if hits.get(w['id'])!=w['text'] or w['text'] not in agent['prompt']:
                    raise ValueError('lost memory')
    elif ops: raise ValueError('unexpected memory')
    total=0
    for x in (a,b,z):
        u=x['usage']
        if (u['prompt_tokens']+u['completion_tokens']!=u['total_tokens'] or
            u['total_tokens']<=0 or u['prompt_tokens_details']['cached_tokens']!=0 or
            (x['finish']=='stop' and json.loads(x['raw'])!=x['output'])):
            raise ValueError('invalid usage or output')
        total+=u['total_tokens']
    revenue,profit=ref
    lines=[next(k for k,line in enumerate(c['lines'],1) if line.endswith(' FY26 '+f+': '+str(v)))
           for f,v in zip(('Revenue','Operating profit'),ref)]
    f=a['bound']
    for key in ('revenue','profit'):
        index=a['output'].get(key+'_line')
        if index!=f.get(key+'_line') or (1<=(index or 0)<=len(c['lines']) and
                f.get(key)!=int(c['lines'][index-1].split(': ')[1])):
            raise ValueError('changed binding')
    y=b['output'].get('margin')
    tests=[f.get('revenue')==revenue,f.get('profit')==profit,
           [f.get('revenue_line'),f.get('profit_line')]==lines,
           y is not None and abs(Decimal(str(y))-100*Decimal(profit)/revenue)<=Decimal('.01'),
           z['output'].get('supported') is (10*profit>=revenue)]
    return dict(case=c['id'],lines=len(c['lines']),arm=r['mode'],tokens=total,seconds=r['seconds'],
                verdict=int(tests[-1]),quality=sum(tests)/5)

def audit(d):
    for path,want in json.loads((d/'record.json').read_text())['sha256'].items():
        if bound.digest(path)!=want: raise ValueError('changed '+path)
    runs=[json.loads(s) for s in (d/'runs.jsonl').read_text(encoding='utf8').splitlines()]
    spec=list(stream())
    if [(r['case'],r['mode']) for r in runs]!=[(c['id'],m) for c,order,_ in spec for m in order]:
        raise ValueError('wrong pairs or order')
    if len({a['request_id'] for r in runs for a in r['agents']})!=162: raise ValueError('duplicate ID')
    rows=[check(r,spec[r['case']-1][0],spec[r['case']-1][2]) for r in runs]
    out=[]
    for n in (*SIZES,0):
        for arm in ARMS:
            f=[r for r in rows if r['arm']==arm and (not n or r['lines']==n)]
            out.append(dict(lines=n,arm=arm,n=len(f),tokens=sum(x['tokens'] for x in f),
                       mean_s=statistics.mean(x['seconds'] for x in f),
                       quality=statistics.mean(x['quality'] for x in f),
                       verdict=sum(x['verdict'] for x in f),failed=[x['case'] for x in f if not x['verdict']]))
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--run',action='store_true')
    args=parser.parse_args()
    if args.run: launch(args.folder)
    result=json.dumps(audit(args.folder),indent=2)
    if args.run: (args.folder/'summary.json').write_text(result)
    print(result)
