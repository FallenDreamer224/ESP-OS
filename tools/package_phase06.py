"""Package a clean validated Phase 0.6 commit with verified firmware components."""
import argparse,hashlib,json,shutil,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def digest(data):return hashlib.sha256(data).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',required=True);a=p.parse_args();out=Path(a.output_dir).resolve();out.mkdir(parents=True,exist_ok=True)
    if out==ROOT or ROOT in out.parents:raise RuntimeError('Release output must be outside the checkout')
    if subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip():raise RuntimeError('Commit validated changes before packaging')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();files=[s for s in subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0') if s]
    if any(Path(f).parts[0] in {'.venv','backups','logs','userdata','.git','.env','builds'} for f in files):raise RuntimeError('Private/local files unexpectedly tracked')
    artifact=json.loads((ROOT/'data/phase06/artifacts.json').read_text());summary=json.loads((ROOT/'data/phase06/summary.json').read_text());expected=artifact['binaries'];components=['boot_app0.bin','core.ino.bin','core.ino.bootloader.bin','core.ino.partitions.bin']
    for name in components:
        if digest((ROOT/'builds/core'/name).read_bytes())!=expected[name]:raise RuntimeError('Firmware drift after validation: '+name)
    for name,sha in artifact['sources'].items():
        if digest((ROOT/name).read_bytes())!=sha:raise RuntimeError('Source drift after artifact audit: '+name)
    if summary['automated_counts']['failed'] or summary['automated_counts']['blocked']:raise RuntimeError('Unresolved final suite failures/blocks')
    release={'phase':'0.6','commit':commit,'firmware':'0.6.0','protocol':1,'automated':summary['automated_counts'],'native_audit_checks':summary['native_audit_counts'],'private_backups_included':False,'binary_sha256':{n:expected[n] for n in components},'provenance':summary['provenance'],'note':'Preserved Windows environment required. ESP32 owns job coordination; ComfyUI diffusion executes on the local Windows GPU. Fixtures and actual generation are labelled. See PHASE_0.6_REPORT.md for actual measurements/limits and explicit skipped coverage. No OTA installer/TLS/station mode or unrestricted model graphs.'}
    archive=out/'ESP-OS-Phase-0.6.zip';manifest={}
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        def add(name,data):z.writestr('ESP-OS/'+name,data);manifest[name]=digest(data)
        for name in files:add(name,(ROOT/name).read_bytes())
        for name in components:add('builds/core/'+name,(ROOT/'builds/core'/name).read_bytes())
        add('builds/core/sha256.json',json.dumps(release['binary_sha256'],indent=2).encode());add('RELEASE.json',json.dumps(release,indent=2).encode())
        z.writestr('ESP-OS/MANIFEST.sha256',''.join(f'{sha}  {name}\n' for name,sha in sorted(manifest.items())))
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:raise RuntimeError('ZIP integrity check failed')
        for name,sha in manifest.items():
            if digest(z.read('ESP-OS/'+name))!=sha:raise RuntimeError('Package manifest mismatch: '+name)
    deliverables=[archive]
    for name,target in [('PHASE_0.6_REPORT.md','PHASE_0.6_REPORT.md'),('RESOURCE_BUDGET.md','Phase06-RESOURCE_BUDGET.md'),('IMAGE_AI.md','Phase06-IMAGE_AI.md'),('COMFYUI_INTEGRATION.md','Phase06-COMFYUI_INTEGRATION.md'),('PROTOCOL.md','Phase06-PROTOCOL.md'),('ROADMAP.md','Phase06-ROADMAP.md')]:
        shutil.copy2(ROOT/'docs'/name,out/target);deliverables.append(out/target)
    for source,target in [('README.md','Phase06-README.md'),('data/phase06/summary.json','Phase06-TEST_RESULTS.json'),('data/phase06/baseline.json','Phase06-BASELINE.json'),('data/phase06/native-export.png','Phase06-native-generated.png'),('data/phase06/example-seed42.png','Phase06-example-seed42.png'),('data/phase06/partitions.json','Phase06-PARTITIONS.json'),('data/phase06/native-desktop.png','Phase06-native-desktop.png')]:
        shutil.copy2(ROOT/source,out/target);deliverables.append(out/target)
    release_file=out/'Phase06-RELEASE.json';release_file.write_text(json.dumps(release,indent=2)+'\n',encoding='utf-8');deliverables.append(release_file)
    hashes={p.name:digest(p.read_bytes()) for p in deliverables};(out/'Phase06-SHA256SUMS.txt').write_text(''.join(f'{sha}  {name}\n' for name,sha in sorted(hashes.items())),encoding='ascii')
    print(json.dumps({'commit':commit,'archive':str(archive),'bytes':archive.stat().st_size,'files':len(manifest),'sha256':hashes[archive.name]},indent=2))
if __name__=='__main__':main()
