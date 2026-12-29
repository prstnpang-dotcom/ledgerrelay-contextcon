"""Run one synthetic case without touching the benchmark or loading labels."""
import argparse, json
from pathlib import Path
import bound, meko
p=argparse.ArgumentParser()
p.add_argument('case',type=int,choices=range(1,11))
p.add_argument('arm',choices=['full','meko','compact'])
args=p.parse_args()
if args.arm=='meko':
    print(meko.check())
case=json.loads(Path('cases.json').read_text())[args.case-1]
print(case['name'],*case['lines'],sep='\n')
r=bound.run(case,args.arm)
for a in r['agents']:
    print(a['role'],a.get('bound',a['output']),a['usage']['total_tokens'],'tokens')
for op in r['operations']:
    print(op['action'],op.get('id') or [h['id'] for h in op['hits']])
print(round(r['seconds'],3),'seconds')
