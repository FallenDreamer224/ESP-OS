"""Observe BLE over the air and validate AP association using this computer.

Temporarily connects the existing Wi-Fi adapter to the diagnostic AP, then restores
its existing saved network profile. Never reads the user's Wi-Fi password.
"""

if __name__ == '__main__':
    from network_policy import block_laptop_wifi_changes
    block_laptop_wifi_changes()

import json
from pathlib import Path
import re
import subprocess
import tempfile
import time
import sys
from hardware_diagnostic import DiagnosticClient, detect_port, event

ROOT=Path(__file__).resolve().parents[1]

def main():
    folder=ROOT/'data/phase01'
    folder.mkdir(parents=True,exist_ok=True)
    output={'tests':[],'commands':[],'usb':[]}
    def save():
        (folder/'host-radio.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
    def run(args,timeout=30):
        p=subprocess.run(args,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
        output['commands'].append({'args':args,'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
        save()
        return p
    def check(name,status,detail):
        output['tests'].append({'name':name,'status':status,'detail':detail})
        print(status.upper()+': '+name+' '+str(detail),flush=True)
        save()
    with (folder/'host-radio.jsonl').open('w',encoding='utf-8') as evidence:
        client=DiagnosticClient(detect_port(),evidence)
        try:
            for command,key in [('WIFI','wifi'),('BLE','ble'),('CLASSIC','classic')]:
                records=client.request(command)
                output['usb'].extend(records)
                if not event(records,key).get('ok'):
                    raise RuntimeError(command+' initialization failed')
            powershell=r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
            observed=run([powershell,'-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(ROOT/'scripts/observe-ble.ps1')],35)
            try:
                ble=json.loads(observed.stdout.strip())
                check(ble['name'],ble['status'],ble)
            except (ValueError,KeyError):
                check('external_ble_reception','blocked',observed.stderr or observed.stdout)
            interfaces=run(['netsh','wlan','show','interfaces']).stdout
            profile=re.search(r'^\s*Profile\s*:\s*(.+)$',interfaces,re.M)
            interface=re.search(r'^\s*Name\s*:\s*(.+)$',interfaces,re.M)
            if not profile or not interface:
                check('ap_client_connectivity','blocked','No connected adapter with a saved profile available for automatic restoration')
                return
            original=profile.group(1).strip()
            adapter=interface.group(1).strip()
            temporary_profile='ESP-OS-Phase01'
            if temporary_profile in run(['netsh','wlan','show','profiles']).stdout:
                check('ap_client_connectivity','blocked','Temporary profile name already exists; preserving existing configuration')
                return
            xml='''<?xml version="1.0"?><WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1"><name>ESP-OS-Phase01</name><SSIDConfig><SSID><name>ESP-OS-Diagnostic</name></SSID></SSIDConfig><connectionType>ESS</connectionType><connectionMode>manual</connectionMode><MSM><security><authEncryption><authentication>WPA2PSK</authentication><encryption>AES</encryption><useOneX>false</useOneX></authEncryption><sharedKey><keyType>passPhrase</keyType><protected>false</protected><keyMaterial>esp-os-01-local</keyMaterial></sharedKey></security></MSM></WLANProfile>'''
            path=Path(tempfile.mkdtemp(prefix='esp-os-wlan-'))/'diagnostic.xml'
            path.write_text(xml,encoding='utf-8')
            connected=False
            try:
                added=run(['netsh','wlan','add','profile',f'filename={path}',f'interface={adapter}','user=current'])
                if added.returncode:
                    check('ap_client_connectivity','blocked','Windows refused temporary WLAN profile')
                    return
                run(['netsh','wlan','connect',f'name={temporary_profile}',f'interface={adapter}'])
                deadline=time.monotonic()+25
                while time.monotonic()<deadline:
                    current=run(['netsh','wlan','show','interfaces']).stdout
                    if re.search(r'^\s*SSID\s*:\s*ESP-OS-Diagnostic\s*$',current,re.M):
                        connected=True
                        break
                    time.sleep(1)
                ping=run(['ping','-n','3','-w','1500','192.168.4.1'])
                ap=event(client.request('WIFI'),'wifi')
                output['usb'].append(ap)
                ok=connected and ping.returncode==0 and ap.get('ap_clients',0)>0
                check('ap_client_connectivity','passed' if ok else 'failed',{'connected':connected,'ping_exit':ping.returncode,'esp32_clients':ap.get('ap_clients')})
            finally:
                run(['netsh','wlan','connect',f'name={original}',f'interface={adapter}'])
                restored=False
                deadline=time.monotonic()+25
                while time.monotonic()<deadline:
                    current=run(['netsh','wlan','show','interfaces']).stdout
                    m=re.search(r'^\s*Profile\s*:\s*(.+)$',current,re.M)
                    if m and m.group(1).strip()==original:
                        restored=True
                        break
                    time.sleep(1)
                check('original_wifi_restored','passed' if restored else 'failed',original)
                run(['netsh','wlan','delete','profile',f'name={temporary_profile}',f'interface={adapter}'])
                path.unlink(missing_ok=True)
        except (RuntimeError,OSError,subprocess.SubprocessError) as exc:
            check('host_radio_validation','blocked',str(exc))
        finally:
            try:
                output['usb'].extend(client.request('STOP'))
            finally:
                client.close()
                save()

if __name__=='__main__':
    main()
    statuses=[t['status'] for t in json.loads((ROOT/'data/phase01/host-radio.json').read_text())['tests']]
    sys.exit(1 if 'failed' in statuses else 2 if 'blocked' in statuses else 0)
