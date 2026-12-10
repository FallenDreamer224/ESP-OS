"""Read-only provenance/preservation audit; no device writes or credential reads."""
from pathlib import Path
import argparse,hashlib,json,subprocess,struct,sys
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools')]
from generate_remote_assets import generate
BASE='0e9bcc5adfe0ac929adbf99b4d0955008026e7d5'
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--verification',default='flash-verification');parser.add_argument('--phase',choices=['07','08','09'],default='07');args=parser.parse_args()
 if not args.verification.isascii() or not args.verification.replace('-','').isalnum():raise ValueError('Invalid verification label')
 d=ROOT/('data/phase'+args.phase);generate(True);checks=[]
 def check(name,ok,detail=None):
  checks.append({'name':name,'status':'passed' if ok else 'failed','detail':detail});assert ok,name
 files=subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],cwd=ROOT).decode().splitlines()
 protected=[f for f in files if f.startswith(tuple('data/phase%02d/'%i for i in range(1,7))) or f.startswith(('recovery/','firmware/diagnostic/','configs/')) or f in ['requirements-lock.txt','logs/environment.txt','START_ESP_OS.bat'] or f.startswith('docs/PHASE_0.')]
 batch=subprocess.Popen(['git','cat-file','--batch'],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
 try:
  for name in protected:
   batch.stdin.write((BASE+':'+name+'\n').encode());batch.stdin.flush();header=batch.stdout.readline().split();size=int(header[2]);original=batch.stdout.read(size);assert batch.stdout.read(1)==b'\n';current=(ROOT/name).read_bytes()
   check('preserved_'+name,current==original or b'\0' not in original and current.replace(b'\r\n',b'\n')==original.replace(b'\r\n',b'\n'))
 finally:batch.stdin.close();batch.wait(timeout=10)
 binaries=json.loads((ROOT/'builds/core/sha256.json').read_text());verification=json.loads((d/(args.verification+'.json')).read_text())
 for part in verification['components']:check('verified_'+part['name'],sha((ROOT/'builds/core'/part['name']).read_bytes())==part['sha256']==binaries[part['name']])
 old=json.loads((ROOT/'data/phase06/artifacts.json').read_text())['binaries']
 for name in ['boot_app0.bin','core.ino.bin','core.ino.bootloader.bin','core.ino.partitions.bin']:check('recovery06_'+name,sha((ROOT/'recovery/phase06'/name).read_bytes())==old[name])
 cache=Path(json.loads((ROOT/'builds/core/compiler-cache.json').read_text())['path'])/'sketch'
 for source in (ROOT/'firmware/core').iterdir():
  if source.suffix in ['.cpp','.h']:
   compiled=(cache/source.name).read_bytes().replace(b'\r\n',b'\n');original=source.read_bytes().replace(b'\r\n',b'\n')
   if compiled.startswith(b'#line 1 ') and source.name.encode() in compiled.split(b'\n',1)[0]:compiled=compiled.split(b'\n',1)[1]
   check('compiled_source_'+source.name,compiled==original,'Only Arduino-generated leading #line and text line endings normalized')
 raw=(ROOT/'builds/core/core.ino.partitions.bin').read_bytes();parts=[]
 for offset in range(0,len(raw),32):
  block=raw[offset:offset+32]
  if block[:2]!=b'\xaa\x50':break
  _,type_,subtype,start,size,label,flags=struct.unpack('<HBBII16sI',block);parts.append({'label':label.split(b'\0')[0].decode(),'type':type_,'subtype':subtype,'offset':hex(start),'bytes':size,'flags':flags})
 part={'basis':'Parsed component physically digest-verified by esptool verify-flash; unchanged from Phase 0.6','sha256':sha(raw),'flash_bytes':4194304,'partitions':parts}
 (d/'partitions.json').write_text(json.dumps(part,indent=2)+'\n');check('partition_map_preserved',parts==json.loads((ROOT/'data/phase06/partitions.json').read_text())['partitions'])
 sources={str(p.relative_to(ROOT)).replace('\\','/'):sha(p.read_bytes()) for folder in ['firmware/core','desktop','tools','scripts'] for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
 artifact={'baseline_commit':BASE,'firmware':verification['after']['firmware'],'sources':sources,'binaries':binaries,'verified_components':verification['components'],'physical_verification':args.verification+'.json'}
 (d/'artifacts.json').write_text(json.dumps(artifact,indent=2)+'\n');(d/'preservation.json').write_text(json.dumps({'tests':checks,'protected_files':len(protected),'line_endings':'Text-only Git LF/Windows CRLF equivalence accepted; binary files compared byte-for-byte'},indent=2)+'\n')
 print('PASS',len(checks),'protected',len(protected))
if __name__=='__main__':main()
