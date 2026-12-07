"""Temporary owner-AP test connection; restore the PC's saved network on exit."""
from contextlib import contextmanager
from pathlib import Path
import re,subprocess,tempfile,time,uuid
from xml.sax.saxutils import escape

def wlan(args):
    p=subprocess.run(['netsh','wlan',*args],capture_output=True,text=True,errors='replace',timeout=30)
    if p.returncode:raise RuntimeError('Windows WLAN command failed: '+args[0])
    return p.stdout

@contextmanager
def device_network(credentials,result,before_restore=None):
    before=wlan(['show','interfaces']);names=re.findall(r'^\s*Name\s*:\s*(.+)$',before,re.M)
    if len(names)!=1:raise RuntimeError('Validation requires exactly one Windows Wi-Fi interface')
    adapter=names[0].strip();match=re.search(r'^\s*Profile\s*:\s*(.+)$',before,re.M);original=match.group(1).strip() if match else None
    profile='ESP-OS-Creative04-'+uuid.uuid4().hex[:8];added=False
    ssid=escape(credentials['ssid']);password=escape(credentials['password'])
    xml=f'''<?xml version="1.0"?><WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1"><name>{profile}</name><SSIDConfig><SSID><name>{ssid}</name></SSID></SSIDConfig><connectionType>ESS</connectionType><connectionMode>manual</connectionMode><MSM><security><authEncryption><authentication>WPA2PSK</authentication><encryption>AES</encryption><useOneX>false</useOneX></authEncryption><sharedKey><keyType>passPhrase</keyType><protected>false</protected><keyMaterial>{password}</keyMaterial></sharedKey></security></MSM></WLANProfile>'''
    try:
        with tempfile.TemporaryDirectory(prefix='esp-os-creative04-') as folder:
            path=Path(folder)/'network.xml';path.write_text(xml,encoding='utf-8');wlan(['add','profile',f'filename={path}',f'interface={adapter}','user=current']);added=True
        wlan(['connect',f'name={profile}',f'interface={adapter}']);time.sleep(6)
        current=wlan(['show','interfaces'])
        if not re.search(r'^\s*Profile\s*:\s*'+re.escape(profile)+r'\s*$',current,re.M):raise RuntimeError('PC did not join the ESP32 AP')
        result['owner_ap_joined']=True
        yield
    finally:
        if before_restore:before_restore();time.sleep(.3)
        if added:
            if original:wlan(['connect',f'name={original}',f'interface={adapter}'])
            else:wlan(['disconnect',f'interface={adapter}'])
            time.sleep(5);after=wlan(['show','interfaces'])
            result['original_network_restored']=bool(re.search(r'^\s*Profile\s*:\s*'+re.escape(original)+r'\s*$',after,re.M)) if original else not re.search(r'^\s*Profile\s*:',after,re.M)
            wlan(['delete','profile',f'name={profile}',f'interface={adapter}']);result['temporary_profile_removed']=True
