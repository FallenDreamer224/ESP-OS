from pathlib import Path
import shutil,json,hashlib,zipfile,subprocess
R=Path(__file__).resolve().parents[1];D=R/'builds/release10/dist/ESP OS';O=R/'releases/1.0.0-rc.1';S=Path(__file__).parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Build manifests describe the actual tested executables and approved image.
entries=[{'file':p.relative_to(D).as_posix(),'size':p.stat().st_size,'sha256':digest(p)} for p in sorted(D.rglob('*')) if p.is_file() and p.name!='payload-manifest.json']
(D/'payload-manifest.json').write_text(json.dumps({'schema':1,'release':'1.0.0-rc.1','channel':'release candidate','final_acceptance':False,'firmware':'repair071b0.7.1','files':entries},indent=2)+'\n',encoding='utf-8')
# Recovery is public approved components only, never raw affected-region data.
with zipfile.ZipFile(O/'ESP-OS-repair071b-0.7.1-Recovery.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted((R/'recovery/phase08').iterdir()):
  if p.is_file() and p.suffix in ['.bin','.json']:z.write(p,'recovery/'+p.name)
 z.write(R/'docs/FIRMWARE_HUB.md','FIRMWARE_HUB.md');z.write(R/'QUICK_START.md','QUICK_START.md')
# Explicit corresponding source allowlist; no source evidence, credentials,
# trained checkpoints, generated content, working directories or private paths.
source=[]
for folder in ['desktop','firmware/core','release/licenses','assets','recovery/phase08']:
 source.extend(p for p in (R/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
for n in ['release/gui_entry.py','release/tools_entry.py','release/build_release.py','release/package_installer.py','release/esp_os.spec','release/installer.nsi','release/version.txt','release/BUILD.md','tools/hardware_diagnostic.py','tools/project.py','tools/phase07_release_gate.py','tools/network_policy.py','README.md','QUICK_START.md','CHANGELOG.md','AGENTS.md','requirements-lock.txt','configs/hardware.conf','configs/core.json','START_ESP_OS.bat']:
 if (R/n).is_file():source.append(R/n)
source=[p for p in source if p!=R/'tools/project.py']
for n in ['PHASE_1.0_REPORT.md','PHASE_0.8_REPORT.md','REMOTE_PC.md','PROTOCOL.md','RESOURCE_BUDGET.md','FIRMWARE_HUB.md','REMOTE_PC_SECURITY.md','ROADMAP.md']:source.append(R/'docs'/n)
for p in (D/'third-party-source').rglob('*'):
 if p.is_file():source.append(p)
for p in (D/'licenses').rglob('*'):
 if p.is_file():source.append(p)
with zipfile.ZipFile(O/'ESP-OS-1.0.0-rc.1-Source.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(set(source)):
  name=p.relative_to(D).as_posix() if p.is_relative_to(D) else p.relative_to(R).as_posix()
  if p.suffix in ['.py','.md','.txt','.json','.spec','.nsi','.cpp','.h']:
   assert 'C:\\Users\\yev' not in p.read_text(encoding='utf-8',errors='replace'),name
  z.write(p,'ESP OS Source/'+name)
# Version the evidence of the actual build inputs; no implicit final promotion.
print('Payload manifest, public recovery and corresponding source archives prepared')
