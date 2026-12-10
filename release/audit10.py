"""Finite preservation and public payload audit, without printing secret values."""
from pathlib import Path
import subprocess,hashlib,json,re,ast,sys
R=Path(__file__).resolve().parents[1];out=R/'data/phase10'/('static-audit-final.json' if '--final' in sys.argv else 'static-audit.json');assert not out.exists()
base='de794aa';names=subprocess.check_output(['git','ls-tree','-r','--name-only',base],cwd=R).decode().splitlines()
allowed={'README.md','.gitignore','AGENTS.md','desktop/firmware_hub.py','desktop/image_ai_page.py','desktop/main.py','desktop/neural_page.py','desktop/pixelforge_page.py','desktop/remote_guard_link.py','desktop/remote_page.py','desktop/shell_ui.py','docs/ROADMAP.md','docs/PHASE_0.7_REPORT.md','docs/PHASE_0.7.1_REPORT.md'}
checks=[]
def check(name,ok):checks.append({'name':name,'status':'passed' if ok else 'failed'})
batch=subprocess.Popen(['git','cat-file','--batch'],cwd=R,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
try:
 for n in names:
  if n in allowed:continue
  batch.stdin.write((base+':'+n+'\n').encode());batch.stdin.flush();header=batch.stdout.readline().split();size=int(header[2]);old=batch.stdout.read(size);assert batch.stdout.read(1)==b'\n';p=R/n;new=p.read_bytes() if p.is_file() else b''
  check('preserved_'+n,new==old or b'\0' not in old and new.replace(b'\r\n',b'\n')==old.replace(b'\r\n',b'\n'))
finally:batch.stdin.close();batch.wait(10)
for p in (R/'desktop').glob('*.py'):ast.parse(p.read_text(encoding='utf-8'));check('syntax_'+p.name,True)
D=R/'builds/release10/dist/ESP OS';files=[p for p in D.rglob('*') if p.is_file()];issues=[]
for p in files:
 rel=p.relative_to(D).as_posix();lower=rel.lower()
 if any(x in p.parts for x in ['.venv','userdata','backups','data','__pycache__']) or p.suffix.lower() in ['.safetensors','.ckpt','.nn05','.bsv','.nvs'] or any(x in lower for x in ['apps.json','journal.json','nvs.bin','littlefs.bin']):issues.append({'file':rel,'issue':'private_or_checkpoint_path'})
 if p.suffix in ['.md','.txt','.json','.ini']:
  text=p.read_text(encoding='utf-8',errors='replace')
  if re.search(r'C:\\Users\\yev|/Users/yev|C:/Users/yev',text,re.I):issues.append({'file':rel,'issue':'owner_specific_path'})
check('public_payload_no_private_paths_or_weights',not issues)
manifest=json.loads((D/'recovery/phase08/manifest.json').read_text())
for c in manifest['components']:check('approved_recovery_'+c['file'],hashlib.sha256((D/'recovery/phase08'/c['file']).read_bytes()).hexdigest()==c['sha256'])
check('no_firmware_source_changes',not any(n.startswith('firmware/') for n in subprocess.check_output(['git','diff','--name-only',base],cwd=R).decode().splitlines()))
record={'baseline':base,'tests':checks,'payload_files':len(files),'payload_bytes':sum(p.stat().st_size for p in files),'public_payload_findings':issues,'counts':{s:sum(c['status']==s for c in checks) for s in ['passed','failed']}}
out.write_text(json.dumps(record,indent=2)+'\n');print(json.dumps({k:v for k,v in record.items() if k!='tests'},indent=2))
if record['counts']['failed']:raise SystemExit(1)
