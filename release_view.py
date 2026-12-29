"""Build a portable trace explorer from recorded, sanitized runs."""
from pathlib import Path
import json, fresh, confirm

def rows():
    root=Path('evidence/scale18')
    checked=confirm.report(root)
    traces=[json.loads(r) for r in (root/'runs.jsonl').read_text().splitlines()]
    data=[]
    for c,_,_ in fresh.stream():
        i=c['id']
        arms={r['mode']:r for r in traces if r['case']==i}
        costs={m:sum(a['usage']['total_tokens'] for a in r['agents']) for m,r in arms.items()}
        r=arms['meko']
        x,y,z=r['agents']
        guard=confirm.reconcile(c['lines'],r)
        ids=[op['id'] for op in r['operations'] if op['action']=='add']
        data.append(dict(id=i,name=c['name'],lines=c['lines'],bound=x['bound'],raw=y['output']['margin'],
                         review=z['output']['supported'],flags=guard['flags'],costs=costs,ids=ids))
    return data

if __name__=='__main__':
    text=Path('viewer.tpl').read_text(encoding='utf8').replace('DATA_BLOCK',json.dumps(rows()).replace('<',r'\u003c'))
    Path('index.html').write_text(text, encoding='utf8')
