"""Explicit USB recovery of a validation-only safe-mode observation; no Flash erase."""
import json
from pathlib import Path
from validate_core import connect
ROOT=Path(__file__).resolve().parents[1];d=ROOT/'data/phase07';target=d/'candidate8-safe-recovery.json';assert not target.exists()
with (d/'candidate8-safe-recovery.jsonl').open('w') as evidence:
 c=connect(evidence)
 try:
  before=c.request('STATUS')['data'];record={'before':before,'logs':c.request('LOGS')['data'],'context':'Safe mode observed after component verification with repeated reset. Exact trigger not independently proven; firmware guard is unchanged.'}
  if before['safe_mode']:
   assert before['heap_integrity'] and before['fs_ready'] and before['watchdog'];result=c.request('SAFE CLEAR');assert result['ok'];record['maintenance_command']='SAFE CLEAR'
  record['after']=c.request('STATUS')['data'];assert not record['after']['safe_mode'];target.write_text(json.dumps(record,indent=2)+'\n');print('PASS existing USB maintenance recovery; heap/filesystem/watchdog healthy')
 finally:c.close()
