"""Verify final host restore preflight against physical FileVault data."""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from desktop.filevault import FileVault,verify_backup,digest_file
from validate_core import connect
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'data/phase03'
def main():
 r={'tests':[]}
 def check(n,ok):
  r['tests'].append({'name':n,'status':'passed' if ok else 'failed'});print(n,ok,flush=True)
  if not ok:raise AssertionError(n)
 with (D/'final-backup.jsonl').open('w') as log:
  c=connect(log);v=FileVault(c)
  try:
   c.request('START filevault');dirs,files=v.walk();expected={'/accept/persistent.bin','/gui-file.txt','/native-preview.txt','/native-preview.png'}
   check('only_task_owned_fixtures_restored',set(files)==expected)
   before={p:v.stat(p)['sha256'] for p in files};archive=D/'final-backup.zip';manifest=v.backup(archive)
   check('final_backup_verified',verify_backup(archive)==manifest);plan=v.restore_plan(archive);check('entry_metadata_capacity_preflight',plan['fits'] and plan['entries_after']==len(dirs)+len(files));check('all_replacements_previewed',set(plan['replacements'])==expected)
   v.restore(archive,replace=True);after={p:v.stat(p)['sha256'] for p in files};check('physical_restore_hashes_preserved',after==before);check('post_restore_allocator_integrity',v.call('STATUS')['heap_integrity']);r['preview']=plan;r['sha256']=after;r['status']=v.call('STATUS')
  except Exception as exc:r['error']=repr(exc);raise
  finally:c.close();(D/'final-backup.json').write_text(json.dumps(r,indent=2))
if __name__=='__main__':main()
