"""Package a clean committed Phase 0.3 checkout plus verified firmware components."""
import argparse,hashlib,json,shutil,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def digest(data):return hashlib.sha256(data).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',required=True);args=p.parse_args();output=Path(args.output_dir).resolve();output.mkdir(parents=True,exist_ok=True)
 if output==ROOT or ROOT in output.parents:raise RuntimeError('Release output must be outside the source checkout')
 if subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip():raise RuntimeError('Commit validated changes before packaging')
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();files=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0');files=[f for f in files if f]
 blocked={'.venv','backups','logs','.git','.env'}
 if any(Path(f).parts[0] in blocked for f in files):raise RuntimeError('Private/local files unexpectedly tracked')
 expected=json.loads((ROOT/'data/phase03/artifacts.json').read_text())['binaries'];components=['boot_app0.bin','core.ino.bin','core.ino.bootloader.bin','core.ino.partitions.bin']
 for name in components:
  if digest((ROOT/'builds/core'/name).read_bytes())!=expected[name]:raise RuntimeError('Firmware changed after physical validation')
 release={'phase':'0.3','commit':commit,'firmware':'0.3.0','protocol':1,'automated':json.loads((ROOT/'data/phase03/summary.json').read_text())['automated_counts'],'private_backups_included':False,'binary_sha256':{n:expected[n] for n in components},'note':'Preserved environment required. No installer/OTA/TLS/station mode. See PHASE_0.3_REPORT.md for exact coverage and earlier-build regression provenance.'}
 archive=output/'ESP-OS-Phase-0.3.zip';manifest={}
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  def add(name,data):z.writestr('ESP-OS/'+name,data);manifest[name]=digest(data)
  for name in files:add(name,(ROOT/name).read_bytes())
  for name in components:add('builds/core/'+name,(ROOT/'builds/core'/name).read_bytes())
  add('builds/core/sha256.json',json.dumps(release['binary_sha256'],indent=2).encode())
  add('RELEASE.json',json.dumps(release,indent=2).encode())
  z.writestr('ESP-OS/MANIFEST.sha256',''.join(f'{sha}  {name}\n' for name,sha in sorted(manifest.items())))
 with zipfile.ZipFile(archive) as z:
  if z.testzip() is not None:raise RuntimeError('ZIP integrity check failed')
  for name,sha in manifest.items():
   if digest(z.read('ESP-OS/'+name))!=sha:raise RuntimeError('Package manifest verification failed')
 for name in ['PHASE_0.3_REPORT.md','RESOURCE_BUDGET.md','STORAGE_DECISION_0.3.md','WIRELESS_SERVICES.md','FILEVAULT.md']:shutil.copy2(ROOT/'docs'/name,output/name)
 shutil.copy2(ROOT/'README.md',output/'README.md');shutil.copy2(ROOT/'data/phase03/summary.json',output/'TEST_RESULTS.json')
 (output/'RELEASE.json').write_text(json.dumps(release,indent=2)+'\n',encoding='utf-8');hashes={f.name:digest(f.read_bytes()) for f in output.iterdir() if f.is_file() and f.name!='SHA256SUMS.txt'};(output/'SHA256SUMS.txt').write_text(''.join(f'{sha}  {name}\n' for name,sha in sorted(hashes.items())),encoding='ascii')
 print(json.dumps({'commit':commit,'archive':str(archive),'bytes':archive.stat().st_size,'files':len(manifest),'sha256':hashes[archive.name]},indent=2))
if __name__=='__main__':main()
