"""Final-binary USB baseline, paging, subtree bounds and throughput."""
import hashlib,json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from validate_core import connect
from validate_filevault import fixture
from desktop.filevault import FileVault
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'data/phase03'
def main():
 r={'tests':[],'samples':[],'transfers':[]}
 def check(n,ok):
  r['tests'].append({'name':n,'status':'passed' if ok else 'failed'});print(n,ok,flush=True)
  if not ok:raise AssertionError(n)
 def save():(DATA/'final-usb.json').write_text(json.dumps(r,indent=2))
 with (DATA/'final-usb.jsonl').open('w',encoding='utf-8') as e:
  c=connect(e);v=FileVault(c)
  def sample(n):r['samples'].append({'stage':n,**v.call('STATUS')});save()
  last=0
  def progress(d):
   nonlocal last
   if time.monotonic()-last>1:sample(d['direction']);last=time.monotonic()
  v.progress=progress
  try:
   c.request('STOP filevault');sample('idle');check('final_hello_bounds',c.handshake['max_request']==192 and c.handshake['max_response']==4096)
   check('filevault_start',c.request('START filevault')['ok']);sample('vault_active')
   check('new_test_namespace',not v.exists('/final-check'));v.call('FV_MKDIR /final-check')
   for i in range(10):v.call(f'FV_MKDIR /final-check/d{i}')
   check('paginated_list_all_entries',len(v.listing('/final-check'))==10)
   v.call('FV_MKDIR /final-check/d0/deep');v.call('FV_MKDIR /final-check/d0/deep/end')
   check('reject_moved_subtree_depth',c.request('FV_RENAME /final-check/d0 /final-check/d1/deeper')['code']=='E_PATH')
   local=DATA/'final-usb-fixture.bin';out=DATA/'final-usb-download.bin';fixture(local,65536)
   r['transfers'].append({'transport':'USB','direction':'upload',**v.upload(local,'/final-check/data.bin')});r['transfers'].append({'transport':'USB','direction':'download',**v.download('/final-check/data.bin',out,True)})
   check('final_usb_sha256',hashlib.sha256(local.read_bytes()).digest()==hashlib.sha256(out.read_bytes()).digest());v.call('FV_DELETE /final-check/data.bin')
   for path in ['/final-check/d0/deep/end','/final-check/d0/deep']+[f'/final-check/d{i}' for i in range(10)]+['/final-check']:v.call('FV_DELETE '+path)
   sample('cleanup');r['warm_heap']=[]
   for i in range(10):r['warm_heap'].append(v.call('STATUS')['heap']);time.sleep(.1)
   check('warm_heap_stable',len(set(r['warm_heap']))==1);check('allocator_integrity',v.call('STATUS')['heap_integrity']);r['build']=json.loads((ROOT/'builds/core/sha256.json').read_text())
  except Exception as exc:r['error']=repr(exc);raise
  finally:save();c.close()
if __name__=='__main__':main()
