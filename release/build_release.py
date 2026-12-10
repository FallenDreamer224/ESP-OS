"""Reproducible host-only frozen build. Never opens serial or flashes firmware."""
from pathlib import Path
import sys,subprocess,json,hashlib,shutil,importlib.metadata as md
R=Path(__file__).resolve().parents[1]
assert (R/'.venv/Scripts/python.exe').exists(),'Use the project virtual environment'
B=R/'builds/release10';B.mkdir(parents=True,exist_ok=True)
stage=B/'public';stage.mkdir(exist_ok=True)
for name in ['assets','recovery/phase08']:
 shutil.copytree(R/name,stage/name,dirs_exist_ok=True)
docs=stage/'docs';docs.mkdir(exist_ok=True)
for name in ['FIRMWARE_HUB.md','REMOTE_PC_SECURITY.md','PROTOCOL.md','RESOURCE_BUDGET.md','PHASE_1.0_REPORT.md','PHASE_0.8_REPORT.md','ROADMAP.md','REMOTE_PC.md']:
 shutil.copy2(R/'docs'/name,docs/name)
for name in ['README.md','QUICK_START.md','CHANGELOG.md']:
 if (R/name).exists():shutil.copy2(R/name,stage/name)
examples=stage/'examples';examples.mkdir(exist_ok=True)
for p in (R/'examples').rglob('*.md'):
 target=examples/p.relative_to(R/'examples');target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
licenses=stage/'licenses';licenses.mkdir(exist_ok=True);shutil.copytree(R/'release/licenses',licenses,dirs_exist_ok=True);notices=[]
names=['PySide6','PySide6_Essentials','PySide6_Addons','shiboken6','numpy','Pillow','pyserial','PyAutoGUI','PyScreeze','PyRect','PyGetWindow','PyMsgBox','pytweening','MouseInfo','pyperclip','psutil','requests','urllib3','certifi','charset-normalizer','idna','esptool','bitstring','bitarray','cryptography','cffi','pycparser','ecdsa','reedsolo','rich','rich-click','click','colorama','markdown-it-py','mdurl','Pygments']
for name in names:
 try:d=md.distribution(name)
 except md.PackageNotFoundError:continue
 entry={'name':d.metadata['Name'],'version':d.version,'license':d.metadata.get('License-Expression') or d.metadata.get('License','See included notices')}
 notices.append(entry)
 for f in d.files or []:
  if any(t in str(f).lower() for t in ['license','copying','notice']) and Path(d.locate_file(f)).is_file():
   dest=licenses/name/str(f).replace('../','').replace('..\\','');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(d.locate_file(f),dest)
# esptool is GPL software; include its corresponding installed Python source,
# package metadata/license and unchanged public source URL, separate from app data.
import esptool
source=stage/'third-party-source/esptool'
for p in Path(esptool.__file__).parent.rglob('*'):
 if p.is_file() and '__pycache__' not in p.parts and p.suffix in ['.py','.json','.stub','.md','.txt']:
  dest=source/p.relative_to(Path(esptool.__file__).parent);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
shutil.copy2(Path(sys.base_prefix)/'LICENSE.txt',licenses/'Python-LICENSE.txt')
(stage/'THIRD_PARTY_NOTICES.json').write_text(json.dumps({'python':sys.version,'components':notices,'esptool_source':'https://github.com/espressif/esptool/tree/v5.7.0','qt':'Qt/PySide shared libraries are dynamically loaded. LGPL notices accompany them; replacement compatible libraries are supported by this one-folder layout. No model checkpoints or ComfyUI are included.'},indent=2),encoding='utf-8')
(B/'build-environment.json').write_text(json.dumps({'python':sys.version,'pyinstaller':md.version('pyinstaller'),'components':notices},indent=2),encoding='utf-8')
spec=R/'release/esp_os.spec'
subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--distpath',str(B/'dist'),'--workpath',str(B/'pyinstaller'),str(spec)],cwd=R,check=True)
dist=B/'dist/ESP OS'
shutil.copytree(B/'dist/ESP OS Tools',dist/'tools',dirs_exist_ok=True)
for p in stage.iterdir():
 if p.is_dir():shutil.copytree(p,dist/p.name,dirs_exist_ok=True)
 else:shutil.copy2(p,dist/p.name)
print(dist)
