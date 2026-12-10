"""Physical authenticated Wi-Fi protocol check; restores the saved PC network."""

if __name__ == '__main__':
    from network_policy import block_laptop_wifi_changes
    block_laptop_wifi_changes()

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from desktop.protocol import Client,TcpTransport
from validate_core import connect

ROOT=Path(__file__).resolve().parents[1]
def main():
    folder=ROOT/'data/phase02';result={'tests':[],'network_commands':[]}
    def save():(folder/'wifi.json').write_text(json.dumps(result,indent=2))
    def check(name,ok):
        result['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save();print(name,ok,flush=True)
        if not ok:raise AssertionError(name)
    def run(args):
        p=subprocess.run(args,capture_output=True,text=True,errors='replace',timeout=30)
        result['network_commands'].append({'command':args,'stdout':p.stdout,'exit':p.returncode});save();return p
    with (folder/'wifi.jsonl').open('w') as evidence:
        usb=connect(evidence);tcp=None;profile='ESP-OS-Core-Phase02';added=False;original=None;path=None;adapter=None
        try:
            check('wifi_start',usb.request('START wifi')['ok']);key=usb.request('NETKEY')['data']
            interfaces=run(['netsh','wlan','show','interfaces']).stdout
            original=re.search(r'^\s*Profile\s*:\s*(.+)$',interfaces,re.M).group(1).strip();adapter=re.search(r'^\s*Name\s*:\s*(.+)$',interfaces,re.M).group(1).strip()
            assert profile not in run(['netsh','wlan','show','profiles']).stdout
            xml=f'''<?xml version="1.0"?><WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1"><name>{profile}</name><SSIDConfig><SSID><name>ESP-OS-Core</name></SSID></SSIDConfig><connectionType>ESS</connectionType><connectionMode>manual</connectionMode><MSM><security><authEncryption><authentication>WPA2PSK</authentication><encryption>AES</encryption><useOneX>false</useOneX></authEncryption><sharedKey><keyType>passPhrase</keyType><protected>false</protected><keyMaterial>{key['password']}</keyMaterial></sharedKey></security></MSM></WLANProfile>'''
            path=Path(tempfile.mkdtemp(prefix='esp-core-wlan-'))/'network.xml';path.write_text(xml)
            check('temporary_profile_added',run(['netsh','wlan','add','profile',f'filename={path}',f'interface={adapter}','user=current']).returncode==0);added=True
            run(['netsh','wlan','connect',f'name={profile}',f'interface={adapter}'])
            time.sleep(7)
            tcp=Client(TcpTransport(),evidence);check('unauthenticated_rejected',tcp.request('HELLO 1')['code']=='E_AUTH');tcp.close();tcp=None;time.sleep(.3)
            tcp=Client(TcpTransport(),evidence);check('wrong_token_rejected',tcp.request('AUTH '+'0'*32)['code']=='E_AUTH');tcp.close();tcp=None;time.sleep(.3)
            tcp=Client(TcpTransport(),evidence);check('authenticated',tcp.request('AUTH '+key['token'])['ok']);check('negotiated',tcp.hello()['protocol']==1)
            check('usb_only_secret',tcp.request('NETKEY')['code']=='E_USB_ONLY');check('transport_teardown_protected',tcp.request('STOP wifi')['code']=='E_TRANSPORT')
            status=tcp.request('STATUS')['data'];result['active_status']=status;check('real_tcp_telemetry',status['wifi'] and status['heap']>65536)
            check('tcp_apps',len(tcp.request('APPS')['data'])==13);check('tcp_start',tcp.request('START pulse')['ok']);check('tcp_stop',tcp.request('STOP pulse')['ok'])
        finally:
            if tcp:tcp.close()
            if original and added:
                run(['netsh','wlan','connect',f'name={original}',f'interface={adapter}']);time.sleep(5)
                current=run(['netsh','wlan','show','interfaces']).stdout
                check('original_network_restored',bool(re.search(r'^\s*Profile\s*:\s*'+re.escape(original)+r'\s*$',current,re.M)))
                run(['netsh','wlan','delete','profile',f'name={profile}',f'interface={adapter}'])
            if path:path.unlink(missing_ok=True)
            try:check('wifi_stop',usb.request('STOP wifi')['ok'])
            finally:usb.close();save()

if __name__=='__main__':main()
