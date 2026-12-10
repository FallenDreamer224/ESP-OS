"""Final baseline/component/credential audit; no private backup exports."""
from pathlib import Path
import json,hashlib,subprocess,re,sys
R=Path(__file__).resolve().parents[1];D=R/'data/phase11';out=D/'audit.json';assert not out.exists();base='v1.0.0-rc.1';checks=[]
def check(n,ok):checks.append({'name':n,'status':'passed' if ok else 'failed'});assert ok,n
allowed={'AGENTS.md','README.md','assets/release.json','desktop/pixelforge_page.py','desktop/runtime.py','desktop/studio.py','desktop/studio_widgets.py','docs/PIXELFORGE.md','docs/RESOURCE_BUDGET.md','docs/ROADMAP.md','firmware/core/pixelforge.cpp','firmware/core/protocol.cpp','firmware/core/system.cpp'}
names=subprocess.check_output(['git','ls-tree','-r','--name-only',base],cwd=R,text=True).splitlines();batch=subprocess.Popen(['git','cat-file','--batch'],cwd=R,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
try:
 for name in names:
  if name in allowed:continue
  batch.stdin.write((base+':'+name+'\n').encode());batch.stdin.flush();head=batch.stdout.readline().split();old=batch.stdout.read(int(head[2]));assert batch.stdout.read(1)==b'\n';p=R/name;new=p.read_bytes() if p.is_file() else b'';check('preserved_'+name,new==old or b'\0' not in old and new.replace(b'\r\n',b'\n')==old.replace(b'\r\n',b'\n'))
finally:batch.stdin.close();batch.wait(10)
old=subprocess.check_output(['git','show',base+':firmware/core/pixelforge.cpp'],cwd=R).decode();new=(R/'firmware/core/pixelforge.cpp').read_text(encoding='utf-8');a=lambda t:t[t.index('uint8_t generate('):t.index('bool writeImage(')].replace('\r\n','\n');check('legacy_generator_body_byte_equivalent',a(old)==a(new))
cache=Path(json.loads((R/'builds/core/compiler-cache.json').read_text())['path'])/'sketch'
for p in (R/'firmware/core').iterdir():
 if p.suffix in ['.cpp','.h']:
  original=p.read_bytes().replace(b'\r\n',b'\n');compiled=(cache/p.name).read_bytes().replace(b'\r\n',b'\n')
  if compiled.startswith(b'#line 1 '):compiled=compiled.split(b'\n',1)[1]
  check('compiled_source_'+p.name,compiled==original)
for e in json.loads((R/'releases/1.0.0-rc.1/release-manifest.json').read_text())['artifacts']:
 p=R/'releases/1.0.0-rc.1'/e['file'];check('baseline_distribution_'+e['file'],hashlib.sha256(p.read_bytes()).hexdigest()==e['sha256'])
secret={'password','token','pairing_code','host_key','owner_key','authorization','nonce','credential'};findings=[];files=0
def scan(v,path,file):
 if isinstance(v,dict):
  for k,x in v.items():
   if k.lower() in secret and isinstance(x,str) and x and x not in ['<redacted>','unavailable','not supplied']:findings.append({'file':file,'field':path+'.'+k})
   scan(x,path+'.'+k,file)
 elif isinstance(v,list):
  for i,x in enumerate(v):scan(x,path+'['+str(i)+']',file)
for p in D.rglob('*.json'):
 files+=1;scan(json.loads(p.read_text()),'$',p.relative_to(D).as_posix())
check('known_credential_fields_redacted',not findings)
out.write_text(json.dumps({'baseline':base,'tests':checks,'counts':{'passed':len(checks),'failed':0},'credential_files':files,'credential_findings':findings,'scope':'Protected files exact bytes or text newline equivalence; compiled C++ sources; baseline distributions; known credential field names only, not universal secret detection'},indent=2)+'\n')
print('Passed',len(checks),'checks; credential files',files,'findings',len(findings))
