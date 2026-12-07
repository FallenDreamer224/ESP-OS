"""Read-only Flash filesystem inspection, including preserved Phase 0.1 data."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import subprocess
import tempfile
from hardware_diagnostic import detect_port
from project import ROOT,run

def main():
    temp=Path(tempfile.mkdtemp(prefix='esp-core-inspect-'));image=temp/'littlefs.bin';extracted=temp/'files';extracted.mkdir()
    run([sys.executable,'-m','esptool','--chip','esp32','--port',detect_port(),'--baud','460800','read-flash','0x3b0000','0x40000',image],'phase03-fs-read.txt')
    maker=Path(os.environ['LOCALAPPDATA'])/'Arduino15/packages/esp32/tools/mklittlefs/4.0.2-db0513a/mklittlefs.exe'
    # This Windows build of mklittlefs prefixes './' to extraction directories;
    # use paths relative to a temporary working directory.
    extracted_run=subprocess.run([str(maker),'-u','files','-b','4096','-p','256','-s','262144','littlefs.bin'],cwd=temp,capture_output=True,text=True)
    (ROOT/'logs/phase03-fs-extract.txt').write_text(extracted_run.stdout+extracted_run.stderr)
    extracted_run.check_returncode()
    expected=json.loads((ROOT/'data/phase01/recovery.json').read_text())['after']['fs_token']
    legacy=(extracted/'diagnostic.txt').read_text();core=(extracted/'core-state.txt').read_text()
    result={'tests':[{'name':'phase01_file_preserved','status':'passed' if legacy==expected else 'failed'},{'name':'core_persisted_file','status':'passed' if core=='Phase02Persist' else 'failed'}], 'image_sha256':hashlib.sha256(image.read_bytes()).hexdigest(),'core_file':core}
    (ROOT/'data/phase03/filesystem.json').write_text(json.dumps(result,indent=2))
    backup=ROOT/'backups/phase03';backup.mkdir(parents=True,exist_ok=True);shutil.copy2(image,backup/'littlefs-verified.bin')
    print(json.dumps(result,indent=2));return int(any(t['status']=='failed' for t in result['tests']))
if __name__=='__main__':sys.exit(main())
