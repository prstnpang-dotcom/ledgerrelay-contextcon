"""Read back stored evidence after a local Meko restart. No LLM calls."""
import json, sys, datetime
from pathlib import Path
import meko
root=Path(sys.argv[1])
version=meko.check()
proof=[]
for r in map(json.loads,(root/'runs.jsonl').read_text().splitlines()):
    if r['mode']!='meko':
        continue
    pack,a,_,b,q=r['operations']
    result=json.loads(meko.cli('meko-cli','search',q['query'],'--source','memory','--limit','2',
                               '--datapack',pack['id'],'--json'))['results']['memory']
    hits={h['id']:h['memory'] for h in result}
    if hits!={a['id']:a['text'],b['id']:b['text']}:
        raise RuntimeError('Mismatch on case '+str(r['case']))
    proof.append(dict(case=r['case'],pack=pack['id'],verified=list(hits)))
assert len(proof)==10
with (root/'restart.json').open('x') as f:
    json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),version=version,checks=proof),f,indent=2)
print('PASS 10 packs / 20 memories, exact IDs and contents')
