"""Exercise same-layout ROM-bootloader reinstall and verify persistent data."""
import json
from pathlib import Path
import subprocess
import sys
import time
from hardware_diagnostic import DiagnosticClient, detect_port, event
import project

ROOT=Path(__file__).resolve().parents[1]

def main():
    folder=ROOT/'data/phase01'
    folder.mkdir(parents=True,exist_ok=True)
    report={'tests':[]}
    with (folder/'recovery.jsonl').open('w',encoding='utf-8') as evidence:
        port=detect_port()
        client=DiagnosticClient(port,evidence)
        try:
            before=event(client.request('INFO'),'persistence')
            report['before']=before
        finally:
            client.close()
        subprocess.run([sys.executable,str(ROOT/'tools/project.py'),'upload','--port',port],check=True)
        (folder/'recovery-upload.txt').write_bytes((ROOT/'logs/upload.txt').read_bytes())
        # Explicit on-device comparison against the final binary, independent of
        # the uploader's changed-sector optimization. This resets via RTS after.
        project.run([sys.executable,'-m','esptool','--chip','esp32','--port',port,'--baud','460800','verify-flash','0x10000',ROOT/'builds/diagnostic/diagnostic.ino.bin'],'verify-flash.txt')
        (folder/'verify-flash.txt').write_bytes((ROOT/'logs/verify-flash.txt').read_bytes())
        time.sleep(2)
        client=DiagnosticClient(detect_port(),evidence)
        try:
            records=client.request('INFO')
            after=event(records,'persistence')
            report['after']=after
            report['info']=event(records,'info')
            ping=event(client.request('PING'),'ping')
            ok=bool(before.get('nvs_token')) and before.get('nvs_token')==after.get('nvs_token') and before.get('fs_token')==after.get('fs_token') and after.get('boots',0)>before.get('boots',0) and after.get('fs_ok') and after.get('nvs_ok') and ping.get('ok')
            report['tests']=[
                {'name':'rom_serial_reinstall','status':'passed','detail':'Same compiled bootloader/partition/app reinstalled without whole-chip erase'},
                {'name':'physical_application_verify','status':'passed','detail':'esptool verify-flash matched application bytes at 0x10000'},
                {'name':'recovery_preserves_nvs_and_littlefs','status':'passed' if ok else 'failed','detail':'Readback compared before/after bootloader recovery and physical Flash verification'},
            ]
        finally:
            client.close()
    (folder/'recovery.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2),flush=True)
    return int(any(t['status']!='passed' for t in report['tests']))

if __name__=='__main__':
    sys.exit(main())
