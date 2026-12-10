"""Temporary owner-AP test connection; restore the PC's saved network on exit."""
from contextlib import contextmanager
from network_policy import block_laptop_wifi_changes
from pathlib import Path
import re,subprocess,tempfile,time,uuid
from xml.sax.saxutils import escape

def wlan(args):
    if not args or args[0].lower()!='show':block_laptop_wifi_changes()
    p=subprocess.run(['netsh','wlan',*args],capture_output=True,text=True,errors='replace',timeout=30)
    if p.returncode:raise RuntimeError('Windows WLAN command failed: '+args[0])
    return p.stdout

@contextmanager
def device_network(credentials,result,before_restore=None):
    block_laptop_wifi_changes()  # Before queries, profile files, or any mutation.
    before=wlan(['show','interfaces']);names=re.findall(r'^\s*Name\s*:\s*(.+)$',before,re.M)
    if len(names)!=1:raise RuntimeError('Validation requires exactly one Windows Wi-Fi interface')
    adapter=names[0].strip();match=re.search(r'^\s*Profile\s*:\s*(.+)$',before,re.M);original=match.group(1).strip() if match else None
    profile='ESP-OS-Creative04-'+uuid.uuid4().hex[:8];added=False
    ssid=escape(credentials['ssid']);password=escape(credentials['password'])
    xml=f'''<?xml version="1.0"?><WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1"><name>{profile}</name><SSIDConfig><SSID><name>{ssid}</name></SSID></SSIDConfig><connectionType>ESS</connectionType><connectionMode>manual</connectionMode><MSM><security><authEncryption><authentication>WPA2PSK</authentication><encryption>AES</encryption><useOneX>false</useOneX></authEncryption><sharedKey><keyType>passPhrase</keyType><protected>false</protected><keyMaterial>{password}</keyMaterial></sharedKey></security></MSM></WLANProfile>'''
    try:
        with tempfile.TemporaryDirectory(prefix='esp-os-creative04-') as folder:
            path=Path(folder)/'network.xml';path.write_text(xml,encoding='utf-8');wlan(['add','profile',f'filename={path}',f'interface={adapter}','user=current']);added=True
        # The AP may have appeared after Windows' cached scan. Request a normal
        # fresh scan before the single connect attempt; never change privacy settings.
        import ctypes
        guid_match=re.search(r'^\s*GUID\s*:\s*([0-9a-fA-F-]+)',before,re.M)
        if guid_match:
            api=ctypes.WinDLL('wlanapi');handle=ctypes.c_void_p();version=ctypes.c_ulong()
            api.WlanOpenHandle.argtypes=[ctypes.c_ulong,ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong),ctypes.POINTER(ctypes.c_void_p)]
            api.WlanScan.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p]
            api.WlanCloseHandle.argtypes=[ctypes.c_void_p,ctypes.c_void_p]
            if api.WlanOpenHandle(2,None,ctypes.byref(version),ctypes.byref(handle))==0:
                try:
                    guid=ctypes.create_string_buffer(uuid.UUID(guid_match.group(1)).bytes_le)
                    result['scan_request_code']=api.WlanScan(handle,ctypes.byref(guid),None,None,None)
                    # WlanScan is asynchronous. Keep its handle alive through the
                    # documented four-second driver scan window before connecting.
                    if result['scan_request_code']==0:time.sleep(4)
                finally:api.WlanCloseHandle(handle,None)
        wlan(['connect',f'name={profile}',f'interface={adapter}'])
        begun=time.monotonic();deadline=begun+20
        while True:
            current=wlan(['show','interfaces'])
            if re.search(r'^\s*Profile\s*:\s*'+re.escape(profile)+r'\s*$',current,re.M):break
            if time.monotonic()>=deadline:raise RuntimeError('PC did not join the ESP32 AP within 20 seconds')
            time.sleep(.5)
        result['join_wait_seconds']=time.monotonic()-begun
        # Exclude fresh scan/DHCP transition from physical application timings.
        time.sleep(8);result['post_join_settle_seconds']=8
        result['owner_ap_joined']=True
        # Numeric own-link metadata only; never export unrelated SSIDs or profiles.
        current=wlan(['show','interfaces']);quality={}
        for key,label in [('signal_percent','Signal'),('rx_mbps',r'Receive rate \(Mbps\)'),('tx_mbps',r'Transmit rate \(Mbps\)'),('channel','Channel')]:
            value=re.search(r'^\s*'+label+r'\s*:\s*([0-9.]+)',current,re.M)
            if value:quality[key]=float(value.group(1))
        result['AP_link_quality']=quality
        yield
    finally:
        if before_restore:before_restore();time.sleep(.3)
        if added:
            if original:wlan(['connect',f'name={original}',f'interface={adapter}'])
            else:wlan(['disconnect',f'interface={adapter}'])
            begun=time.monotonic();deadline=begun+15
            while True:
                after=wlan(['show','interfaces'])
                restored=bool(re.search(r'^\s*Profile\s*:\s*'+re.escape(original)+r'\s*$',after,re.M)) if original else not re.search(r'^\s*Profile\s*:',after,re.M)
                if restored or time.monotonic()>=deadline:break
                time.sleep(.5)
            result['original_network_restored']=restored
            result['restore_wait_seconds']=time.monotonic()-begun
            wlan(['delete','profile',f'name={profile}',f'interface={adapter}']);result['temporary_profile_removed']=True
