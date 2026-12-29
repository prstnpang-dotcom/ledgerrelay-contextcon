"""Run from project root. Never read labels during inference."""
from pathlib import Path
import json, sys, time, hashlib, platform
from datetime import datetime, timezone
from ledger import ask
import meko

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def run(c,mode):
    start=time.perf_counter()
    ops=[]
    pack=meko.Pack(ops) if mode=='meko' else None
    header=c['name']+' | FY26 consolidated | USD millions. Claim: FY26 operating margin is at least 10%.\n'
    report='\n'.join(c['lines'])
    x=ask('Extract',header+report+'\nLocate exactly FY26 Revenue and FY26 Operating profit. Return only their line numbers (L3 means 3). Ignore adjusted figures.',
          dict(revenue_line='integer',profit_line='integer'))
    facts=x['output'].copy()
    for field in ('revenue','profit'):
        idx=facts.get(field+'_line',0)
        if 1<=idx<=len(c['lines']):
            facts[field]=int(c['lines'][idx-1].split(': ')[1])
    x['bound']=facts
    lines=[s for i,s in enumerate(c['lines'],1) if i in (facts.get('revenue_line'),facts.get('profit_line'))]
    a='Extract: '+json.dumps(facts)
    if pack:
        k=pack.save(a+'\n'+'\n'.join(lines))
        ctx=pack.read('FY26 revenue and operating profit evidence',[k])
    else:
        ctx=(report+'\n'+a) if mode=='full' else a+'\n'+'\n'.join(lines)
    y=ask('Analyze',header+ctx+'\nCompute FY26 operating profit / revenue * 100 in percentage points. Keep decimals.',{'margin':'number'})
    b='Analysis: '+json.dumps(y['output'])
    if pack:
        j=pack.save(b)
        ctx=pack.read('FY26 operating margin analysis and supporting revenue and profit evidence',[k,j])
    else:
        ctx+='\n'+b
    z=ask('Review',header+ctx+'\nCheck the figures against the cited lines. Is the claim supported? If margin is exactly 10.0, supported is true. Return supported as boolean.',{'supported':'boolean'})
    return dict(case=c['id'],mode=mode,seconds=time.perf_counter()-start,agents=[x,y,z],operations=ops,api_usd=0)

if __name__=='__main__':
    version=meko.check()
    root=Path(sys.argv[1])
    root.mkdir(exist_ok=False)
    manifest=dict(utc=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),meko=version,
        sha256={f:digest(f) for f in ['ledger.py','bound.py','revision.md','meko.py','cases.json','labels.json','protocol.md']})
    (root/'manifest.json').write_text(json.dumps(manifest,indent=2))
    with (root/'runs.jsonl').open('x') as out:
        for c in json.loads(Path('cases.json').read_text()):
            for m in (['compact'] if '--compact' in sys.argv else (['meko','full'] if c['id']%2 else ['full','meko'])):
                row=run(c,m)
                print(json.dumps(row),file=out,flush=True)
                print(c['id'],m,round(row['seconds'],2),[a['output'] for a in row['agents']],flush=True)
