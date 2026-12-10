"""Package a clean, validated Phase 0.7 commit with verified components only."""
import argparse,hashlib,json,shutil,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from phase07_release_gate import require_release_ready
def digest(data):return hashlib.sha256(data).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',required=True);a=p.parse_args();out=Path(a.output_dir).resolve();out.mkdir(parents=True,exist_ok=True)
 if out==ROOT or ROOT in out.parents:raise RuntimeError('Release output must be outside checkout')
 if subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip():raise RuntimeError('Commit validated changes before packaging')
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();files=[s for s in subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0') if s]
 if any(Path(f).parts[0] in {'.venv','backups','logs','userdata','.git','.env','builds'} for f in files):raise RuntimeError('Private/local files unexpectedly tracked')
 artifact=json.loads((ROOT/'data/phase07/artifacts.json').read_text());summary=json.loads((ROOT/'data/phase07/summary.json').read_text());expected=artifact['binaries'];components=['boot_app0.bin','core.ino.bin','core.ino.bootloader.bin','core.ino.partitions.bin']
 for name in components:
  if digest((ROOT/'builds/core'/name).read_bytes())!=expected[name]:raise RuntimeError('Firmware drift: '+name)
 for name,sha in artifact['sources'].items():
  if digest((ROOT/name).read_bytes())!=sha:raise RuntimeError('Source drift after audit: '+name)
 require_release_ready(summary)
 release={'phase':'0.7','commit':commit,'firmware':summary['firmware'],'protocol':1,'automated':summary['automated_counts'],'mobile':summary['mobile_status'],'private_backups_included':False,'binary_sha256':{n:expected[n] for n in components},'provenance':summary['provenance'],'note':'Trusted-local HTTP without TLS. Separate fresh local approval and scoped Windows input. Optional macros/QR, station/Internet control, OTA and Firmware Hub deferred. No raw NVS/LittleFS backups, local approvals, owner credentials or merged image.'}
 archive=out/'ESP-OS-Phase-0.7.zip';manifest={}
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  def add(name,data):z.writestr('ESP-OS/'+name,data);manifest[name]=digest(data)
  for name in files:add(name,(ROOT/name).read_bytes())
  for name in components:add('builds/core/'+name,(ROOT/'builds/core'/name).read_bytes())
  add('builds/core/sha256.json',json.dumps(release['binary_sha256'],indent=2).encode());add('RELEASE.json',json.dumps(release,indent=2).encode());z.writestr('ESP-OS/MANIFEST.sha256',''.join(f'{sha}  {name}\n' for name,sha in sorted(manifest.items())))
 with zipfile.ZipFile(archive) as z:
  if z.testzip():raise RuntimeError('ZIP integrity failure')
  for name,sha in manifest.items():
   if digest(z.read('ESP-OS/'+name))!=sha:raise RuntimeError('Package hash mismatch: '+name)
 deliverables=[archive]
 for name,target in [('PHASE_0.7_REPORT.md','PHASE_0.7_REPORT.md'),('PHASE_0.7.1_REPORT.md','PHASE_0.7.1_REPORT.md'),('REMOTE_PC.md','Phase07-REMOTE_PC.md'),('REMOTE_PC_SECURITY.md','Phase07-REMOTE_PC_SECURITY.md'),('RESOURCE_BUDGET.md','Phase07-RESOURCE_BUDGET.md'),('PROTOCOL.md','Phase07-PROTOCOL.md'),('ROADMAP.md','Phase07-ROADMAP.md')]:shutil.copy2(ROOT/'docs'/name,out/target);deliverables.append(out/target)
 for source,target in [('README.md','Phase07-README.md'),('data/phase07/summary.json','Phase07-TEST_RESULTS.json'),('data/phase07/baseline.json','Phase07-BASELINE.json'),('data/phase07/partitions.json','Phase07-PARTITIONS.json')]:shutil.copy2(ROOT/source,out/target);deliverables.append(out/target)
 release_file=out/'Phase07-RELEASE.json';release_file.write_text(json.dumps(release,indent=2)+'\n');deliverables.append(release_file);hashes={p.name:digest(p.read_bytes()) for p in deliverables};(out/'Phase07-SHA256SUMS.txt').write_text(''.join(f'{sha}  {name}\n' for name,sha in sorted(hashes.items())),encoding='ascii');print(json.dumps({'commit':commit,'archive':str(archive),'bytes':archive.stat().st_size,'files':len(manifest),'sha256':hashes[archive.name]},indent=2))
if __name__=='__main__':main()
