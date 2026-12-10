"""Actual per-user silent installation/uninstallation; never invokes Flash tools."""
from pathlib import Path
import subprocess,os,time,json,winreg,sys
R=Path(__file__).resolve().parents[1];H=Path(os.environ['LOCALAPPDATA']);resume='--resume-default' in sys.argv;out=R/'data/phase10'/('installer10-default.json' if resume else 'installer10b.json');assert not out.exists()
target=H/('Programs/ESP OS' if resume else 'Programs/ESP OS Validation Ã±')
if not resume:assert not target.exists(),'Fresh owned installation directory required'
setup=R/'releases/1.0.0-rc.1/ESP-OS-1.0.0-rc.1-Setup.exe'
key=r'Software\Microsoft\Windows\CurrentVersion\Uninstall\ESP OS'
if resume:
 assert 'ESP-OS-8da3c8b3-1.0' in (target/'esp-os-install.ini').read_text()
 with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key) as k:assert winreg.QueryValueEx(k,'InstallLocation')[0]==str(target)
else:
 try:
  with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key):raise RuntimeError('Preserve preexisting installation; do not overwrite it')
 except FileNotFoundError:pass
profile=H/'ESP OS';sentinel=profile/'userdata/phase10-uninstall-sentinel.txt'
if sentinel.exists():assert sentinel.read_text()=='preserve validation marker\n'
else:sentinel.write_text('preserve validation marker\n',encoding='utf-8')
record={'role':__doc__,'tests':[]}
def save():out.write_text(json.dumps(record,indent=2)+'\n')
def check(name,ok):
 record['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save()
 if not ok:raise AssertionError(name)
if not resume:
 # NSIS explicitly requires /D= to be the final, UNQUOTED remainder.
 # Pass a fixed native command line (no shell), not list2cmdline's quoted arg.
 p=subprocess.run('"'+str(setup)+'" /S /D='+str(target),timeout=90);record['setup_exit']=p.returncode;check('actual_installer_exit_zero',p.returncode==0)
check('actual_installed_files',(target/'ESP OS.exe').is_file() and (target/'tools/ESP OS Tools.exe').is_file())
with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key) as k:
 check('HKCU_per_user_location',winreg.QueryValueEx(k,'InstallLocation')[0]==str(target))
 check('quoted_uninstall_command',winreg.QueryValueEx(k,'UninstallString')[0]=='"'+str(target/'Uninstall.exe')+'"')
menu=Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs/ESP OS';check('Start_Menu_shortcuts',all((menu/n).exists() for n in ['ESP OS.lnk','Quick start.lnk','Uninstall.lnk']))
# Run the installed executable, never the source module.
validation=profile/('validation-installed10default.json' if resume else 'validation-installed10b.json');p=subprocess.run([str(target/'ESP OS.exe'),'--self-test',str(validation)],timeout=30)
check('installed_executable',p.returncode==0 and all(t['status']=='passed' for t in json.loads(validation.read_text())['tests']))
unknown=target/'keep-user-file.txt';unknown.write_text('must survive uninstall\n')
# NSIS _?= runs the uninstaller in place, allowing a meaningful process wait.
p=subprocess.run('"'+str(target/'Uninstall.exe')+'" /S _?='+str(target),timeout=60);record['uninstall_exit']=p.returncode
check('actual_uninstaller_exit_zero',p.returncode==0)
check('uninstall_removed_owned_app',not (target/'ESP OS.exe').exists())
check('uninstall_preserved_unknown_install_file',unknown.read_text()=='must survive uninstall\n')
check('uninstall_preserved_user_data',sentinel.read_text()=='preserve validation marker\n')
check('uninstall_removed_owned_shortcuts',not (menu/'ESP OS.lnk').exists())
try:
 with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key):registered=True
except FileNotFoundError:registered=False
check('uninstall_removed_own_registry',not registered)
# Remove only our verified marker files; leave all actual application data.
sentinel.unlink();unknown.unlink()
if (target/'Uninstall.exe').exists():(target/'Uninstall.exe').unlink()
target.rmdir();record['status']='passed';save();print(json.dumps(record,indent=2))
