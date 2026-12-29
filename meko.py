"""Official CLI only. Do not use a linked or shared instance."""
import json, os, subprocess, time, uuid
from pathlib import Path

def cli(tool,*args):
    cmd=(['wsl.exe','-d','LedgerMeko','-u','ledger','--','/home/ledger/meko-1.20261215.0/bin/'+tool]
         if os.name=='nt' else [tool])
    return subprocess.check_output(cmd+list(args),stderr=subprocess.PIPE,timeout=60).decode()

def check():
    status=cli('meko','status')
    if not any('Cloud' in line and 'not linked' in line for line in status.splitlines()):
        raise RuntimeError('Require unlinked Meko')
    if not any('Context engine' in line and 'ready' in line for line in status.splitlines()):
        raise RuntimeError('Engine not ready')
    return cli('meko','--version').splitlines()[0]

class Pack:
    def __init__(self,log):
        self.log=log
        self.name='ledger-'+uuid.uuid4().hex[:14]
        data=self.call('create_datapack',self.name)
        self.id=data['datapack_id']
        log.append(dict(action='create',name=self.name,id=self.id,seconds=self.elapsed))

    def call(self,*args):
        start=time.perf_counter()
        result=json.loads(cli('meko-cli',*args,'--json'))
        self.elapsed=time.perf_counter()-start
        return result

    def save(self,text):
        data=self.call('add_memory',text,'--datapack',self.id)['results'][0]
        if data['memory']!=text or data['event']!='ADD':
            raise RuntimeError('Memory write mismatch')
        self.log.append(dict(action='add',id=data['id'],text=text,seconds=self.elapsed))
        return data['id']

    def read(self,query,ids):
        rows=self.call('search',query,'--source','memory','--limit','2','--datapack',self.id)['results']['memory']
        hits={r['id']:r['memory'] for r in rows}
        if not set(ids)<=hits.keys():
            raise RuntimeError('Missing evidence')
        self.log.append(dict(action='search',query=query,seconds=self.elapsed,
            hits=[dict(id=r['id'],text=r['memory'],score=r['score']) for r in rows]))
        return '\n'.join(hits[i] for i in ids)
