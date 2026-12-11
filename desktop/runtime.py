"""Release paths and fixed helper dispatch. No device actions at startup."""
from pathlib import Path
import os,sys,json,shutil

VERSION='2.0.0-dev'
def frozen():return bool(getattr(sys,'frozen',False))
def asset_root():return Path(sys.executable).resolve().parent if frozen() else Path(__file__).resolve().parents[1]
def data_root():
 if not frozen():return Path(__file__).resolve().parents[1]
 root=Path(os.environ.get('ESP_OS_DATA_DIR') or Path(os.environ.get('LOCALAPPDATA',Path.home()/'AppData/Local'))/'ESP OS').resolve()
 install=Path(sys.executable).resolve().parent
 if root==install or root.is_relative_to(install):raise ValueError('User data must be outside the installation directory')
 return root
def helper_command(mode,args):
 if mode not in ['esptool','guard']:raise ValueError('Unknown fixed helper')
 if frozen():return [str(Path(sys.executable).parent/'tools/ESP OS Tools.exe'),'--'+mode,*map(str,args)]
 python=asset_root()/'.venv/Scripts/python.exe'
 return [str(python),'-m','esptool' if mode=='esptool' else 'desktop.remote_guardian',*map(str,args)]
def initialize():
 root=data_root();(root/'userdata').mkdir(parents=True,exist_ok=True);(root/'backups').mkdir(exist_ok=True)
 source=asset_root()/'recovery/phase08';target=root/'userdata/firmware-hub/library/repair071b'
 if source.is_dir() and not (target/'manifest.json').exists():
  target.mkdir(parents=True,exist_ok=True)
  for p in source.iterdir():
   if p.suffix in ['.json','.bin']:shutil.copy2(p,target/p.name)
def channel():
 try:return json.loads((asset_root()/'assets/release.json').read_text(encoding='utf-8'))['channel']
 except (OSError,ValueError,KeyError):return 'development'
