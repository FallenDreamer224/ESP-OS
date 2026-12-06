"""Read-only installed environment validation; preserves existing lock/config files."""
import importlib
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]

def main():
    checks=[]
    def check(name,ok,detail):
        checks.append({'name':name,'status':'passed' if ok else 'failed','detail':detail})
    for line in (ROOT/'requirements-lock.txt').read_text().splitlines():
        if '==' not in line:
            continue
        name,wanted=line.strip().split('==',1)
        try:
            actual=metadata.version(name)
            check('package:'+name,actual==wanted,f'expected={wanted}; installed={actual}')
        except metadata.PackageNotFoundError:
            check('package:'+name,False,'not installed')
    for module in ['PySide6.QtCore','PySide6.QtWidgets','numpy','PIL.Image','serial','pyautogui','pytest','PyInstaller']:
        try:
            importlib.import_module(module)
            check('import:'+module,True,'import succeeded')
        except Exception as exc:
            check('import:'+module,False,str(exc))
    check('python',platform.python_version()=='3.13.7',sys.version)
    cli=Path(os.environ['LOCALAPPDATA'])/'Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe'
    from hardware_diagnostic import detect_port
    port=detect_port()
    commands={
        'pip_check':[sys.executable,'-m','pip','check'],
        'git':['git','--version'],
        'arduino_cli':[str(cli),'version'],
        'arduino_cores':[str(cli),'core','list','--format','json'],
        'board_configuration':[str(cli),'board','details','--fqbn',json.loads((ROOT/'configs/diagnostic.json').read_text())['fqbn'],'--format','json'],
        'esptool':[sys.executable,'-m','esptool','version'],
        'serial_ports':[sys.executable,'-m','serial.tools.list_ports','-v'],
        'flash_identity':[sys.executable,'-m','esptool','--port',port,'flash-id'],
        'windows_wifi':['netsh','wlan','show','interfaces'],
    }
    captured={}
    for name,command in commands.items():
        p=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=45)
        captured[name]={'command':command,'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
        if name!='windows_wifi':
            check(name,p.returncode==0,f'exit={p.returncode}')
    output=ROOT/'data/phase01/environment.json'
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps({'utc':datetime.now(timezone.utc).isoformat(),'python_executable':sys.executable,'checks':checks,'commands':captured},indent=2),encoding='utf-8')
    print(json.dumps({'checks':len(checks),'failed':[c for c in checks if c['status']=='failed']},indent=2))
    return int(any(c['status']=='failed' for c in checks))

if __name__=='__main__':
    sys.exit(main())
