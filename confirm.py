"""Evidence guard and memory recovery. Never change the raw model scores."""
from pathlib import Path
from decimal import Decimal
import re, json, statistics, argparse
import meko, fresh

def verify_quote(doc, source, extracted):
    values={}
    for key,field in [('revenue','Revenue'), ('profit','Operating profit')]:
        i=extracted.get(key+'_line')
        if type(i)!=int or not 1<=i<=len(doc): raise ValueError('missing line')
        quote=doc[i-1]
        match=re.fullmatch(r'L'+str(i)+r' FY26 '+field+r': (-?\d+)',quote)
        if not match or quote not in source.splitlines():
            raise ValueError('stale or ungrounded quote')
        v=int(match[1])
        if type(extracted.get(key))!=int or extracted[key]!=v:
            raise ValueError('mismatched amount')
        values[key]=v
    if values['revenue']<=0: raise ValueError('undefined margin')
    return values

def reconcile(doc, row):
    x,y,z=row['agents']
    facts=verify_quote(doc,y['prompt'],x['bound'])
    verify_quote(doc,z['prompt'],x['bound'])
    p,r=facts['profit'],facts['revenue']
    margin=Decimal(100)*p/r
    yes=10*p>=r
    number=y['output'].get('margin')
    if type(number) not in (int,float) or not Decimal(str(number)).is_finite():
        raise ValueError('missing margin')
    flags=[]
    if abs(Decimal(str(number))-margin)>Decimal('0.01'): flags.append('check units / arithmetic')
    if z['output'].get('supported') is not yes: flags.append('check decision')
    return dict(case=row['case'],mode=row['mode'],source=facts,reported=number,
                percent=float(margin),supported=yes,flags=flags)

def retrieve(path):
    version=meko.check()
    checks=[]
    for row in map(json.loads,(path/'runs.jsonl').read_text().splitlines()):
        if row['mode']!='meko': continue
        pack,x,_,y,q=row['operations']
        result=json.loads(meko.cli('meko-cli','search',q['query'],'--source','memory','--limit','2',
                                   '--datapack',pack['id'],'--json'))['results']['memory']
        found={h['id']:h['memory'] for h in result}
        if found!={x['id']:x['text'],y['id']:y['text']}:
            raise ValueError('stale or lost handoff')
        checks.append(dict(case=row['case'],pack=pack['id'],verified=list(found)))
    if len(checks)!=18: raise ValueError('expected 18')
    with (path/'restart.json').open('x') as f: json.dump(dict(version=version,checks=checks),f,indent=2)

def report(d):
    scores=fresh.audit(d)
    found=json.loads((d/'restart.json').read_text())['checks']
    if len(found)!=18 or len({x['pack'] for x in found})!=18: raise ValueError('pack count')
    cases=list(fresh.stream())
    rows=list(map(json.loads,(d/'runs.jsonl').read_text().splitlines()))
    result=[]
    for row in rows:
        doc,_,ref=cases[row['case']-1]
        proof=reconcile(doc['lines'],row)
        if row['mode']=='meko':
            p,x,_,y,_=row['operations']
            rec=found[row['case']-1]
            if rec['case']!=row['case'] or rec['pack']!=p['id'] or set(rec['verified'])!={x['id'],y['id']}:
                raise ValueError('restart proof mismatch')
        if (proof['source']['revenue'],proof['source']['profit'])!=ref:
            raise ValueError('wrong source pair')
        result.append(proof)
    return dict(metrics=scores,records=result,recovered=len(found)*2,
                medians={m:statistics.median(r['seconds'] for r in rows if r['mode']==m) for m in fresh.ARMS})

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--recover',action='store_true')
    p.add_argument('folder',type=Path,nargs='?',default=Path('evidence/scale18'))
    args=p.parse_args()
    if args.recover: retrieve(args.folder)
    r=report(args.folder)
    print('REPLAY / 18 synthetic filings / 54 workflows')
    for x in r['metrics']:
        if not x['lines']:
            print(f"{x['arm']:8} {x['tokens']:6,} tokens   {x['verdict']}/18 verdicts   {x['quality']:.2%} raw quality")
    print(f"Restart proof / {r['recovered']} memories")
    for x in r['records']:
        if x['flags']: print(f"Review {x['case']} / {x['mode']} / model {x['reported']:.6f} / source {x['percent']:.4f}%")
