"""Authenticated physical FileVault TCP benchmarks and credential rotation."""

if __name__ == '__main__':
    from network_policy import block_laptop_wifi_changes
    block_laptop_wifi_changes()

import hashlib,json,re,subprocess,sys,tempfile,time,socket
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from desktop.protocol import Client,TcpTransport
from desktop.filevault import FileVault,remote_path
from validate_core import connect
from validate_filevault import fixture
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'data/phase03'
def main():
    result={'tests':[],'transfers':[],'samples':[],'network_commands':[]}
    def save():(DATA/'wireless.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    def check(name,ok):
        result['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save();print(name,ok,flush=True)
        if not ok:raise AssertionError(name)
    def run(args):
        p=subprocess.run(args,capture_output=True,text=True,errors='replace',timeout=30);result['network_commands'].append({'command':args,'stdout':p.stdout,'exit':p.returncode});save();return p
    with (DATA/'wireless.jsonl').open('w',encoding='utf-8') as evidence:
        usb=connect(evidence);tcp=None;profile='ESP-OS-FileVault-Phase03';original=None;adapter=None;added=False;path=None;original_ssid=None
        try:
            if usb.request('STATUS')['data']['wifi']:usb.request('STOP wifi')
            usb.request('START filevault');old=usb.request('NETKEY')['data'];original_ssid=old['ssid'];check('credential_rotation',usb.request('NETROTATE CONFIRM')['ok']);key=usb.request('NETKEY')['data'];check('independent_new_credentials',key['token']!=old['token'] and key['password']!=old['password'] and key['token']!=key['password'] and len(key['password'])==32)
            check('ap_configuration',usb.request('NETCONFIG ESP-OS-FileVault')['ok']);key=usb.request('NETKEY')['data'];check('wifi_start',usb.request('START wifi')['ok'])
            interfaces=run(['netsh','wlan','show','interfaces']).stdout;original=re.search(r'^\s*Profile\s*:\s*(.+)$',interfaces,re.M).group(1).strip();adapter=re.search(r'^\s*Name\s*:\s*(.+)$',interfaces,re.M).group(1).strip()
            assert profile not in run(['netsh','wlan','show','profiles']).stdout
            xml=f'''<?xml version="1.0"?><WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1"><name>{profile}</name><SSIDConfig><SSID><name>{key['ssid']}</name></SSID></SSIDConfig><connectionType>ESS</connectionType><connectionMode>manual</connectionMode><MSM><security><authEncryption><authentication>WPA2PSK</authentication><encryption>AES</encryption><useOneX>false</useOneX></authEncryption><sharedKey><keyType>passPhrase</keyType><protected>false</protected><keyMaterial>{key['password']}</keyMaterial></sharedKey></security></MSM></WLANProfile>'''
            path=Path(tempfile.mkdtemp(prefix='esp-vault-wlan-'))/'network.xml';path.write_text(xml);check('temporary_profile',run(['netsh','wlan','add','profile',f'filename={path}',f'interface={adapter}','user=current']).returncode==0);added=True
            run(['netsh','wlan','connect',f'name={profile}',f'interface={adapter}']);time.sleep(7)
            tcp=Client(TcpTransport(),evidence);check('unauthorized_file_access_rejected',tcp.request('FV_LIST / 0')['code']=='E_AUTH');tcp.close();tcp=None;time.sleep(.3)
            tcp=Client(TcpTransport(),evidence);check('old_token_rejected',tcp.request('AUTH '+old['token'])['code']=='E_AUTH');tcp.close();tcp=None;time.sleep(.3)
            def connection():
                c=Client(TcpTransport(),evidence);assert c.request('AUTH '+key['token'])['ok'];c.hello();return c
            tcp=Client(TcpTransport(),evidence)
            auth=('1 AUTH '+key['token']+'\n').encode()
            for piece in [auth[:3],auth[3:8],auth[8:18],auth[18:28],auth[28:]]:tcp.transport.write(piece);time.sleep(.08)
            raw=b'';deadline=time.monotonic()+3
            while b'\n' not in raw and time.monotonic()<deadline:raw+=tcp.transport.read()
            check('fragmented_authentication',json.loads(raw)['ok']);tcp.sequence=1;tcp.hello();check('new_token_authenticated',True);check('secret_usb_only',tcp.request('NETKEY')['code']=='E_USB_ONLY')
            tcp.close();tcp=None;time.sleep(.3)
            stalled=connection();before=usb.request('STATUS')['data'];stalled.transport.io.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,512)
            try:stalled.transport.write(b''.join(f'{1000+i} APPS\n'.encode() for i in range(128)))
            except OSError:pass
            time.sleep(2);after=usb.request('STATUS')['data'];check('slow_reader_does_not_reset_core',before['boots']==after['boots'] and not after['safe_mode']);check('bounded_socket_deadline_exercised',any(entry['text']=='network_send_deadline_or_limit' for entry in usb.request('LOGS')['data']));stalled.close();time.sleep(.3)
            tcp=connection()
            sampled=0
            def progress(update):
                nonlocal sampled
                if time.monotonic()-sampled>1:result['samples'].append({'stage':'TCP_'+update['direction'],'offset':update['done'],**usb.request('STATUS')['data'],'transfer':usb.request('FV_STATUS')['data']});save();sampled=time.monotonic()
            v=FileVault(tcp,progress=progress)
            if not v.exists('/wireless'):v.call('FV_MKDIR /wireless')
            local=DATA/'wifi-fixture.bin';out=DATA/'wifi-downloaded.bin';fixture(local,65536);uploaded=v.upload(local,'/wireless/network.bin',replace=bool(v.exists('/wireless/network.bin')));result['transfers'].append({'transport':'TCP','direction':'upload',**uploaded});save();downloaded=v.download('/wireless/network.bin',out,True);result['transfers'].append({'transport':'TCP','direction':'download',**downloaded});save();check('wifi_sha256',uploaded['sha256']==downloaded['sha256'] and local.read_bytes()==out.read_bytes())
            check('quota_config_usb_only',tcp.request('FV_QUOTA 196608')['code']=='E_USB_ONLY')
            original_hash=uploaded['sha256'];stage=v.call('FV_PUT /wireless/network.bin 1:'+hashlib.sha256(b'X').hexdigest());check('unsafe_wifi_stop_rejected',usb.request('STOP wifi')['code']=='E_BUSY')
            tcp.close();tcp=None;time.sleep(.3);tcp=connection();v=FileVault(tcp,progress=progress);check('tcp_disconnect_cleanup',not v.call('FV_STATUS')['busy']);check('tcp_disconnect_preserves_file',v.stat('/wireless/network.bin')['sha256']==original_hash)
            fixture(local,512)
            if v.exists('/wireless/stability.bin'):
                assert v.stat('/wireless/stability.bin')['sha256']==hashlib.sha256(local.read_bytes()).hexdigest(),'Unexpected preexisting test fixture'
                v.call('FV_DELETE /wireless/stability.bin')
            start=time.monotonic();cycles=0
            while time.monotonic()-start<60:
                r=v.upload(local,'/wireless/stability.bin',replace=cycles>0);d=v.download('/wireless/stability.bin',out,True);check('wifi_sustained_hash',r['sha256']==d['sha256']);cycles+=1;time.sleep(.4)
            result['sustained_seconds']=time.monotonic()-start;result['sustained_cycles']=cycles;v.call('FV_DELETE /wireless/stability.bin');v.call('FV_DELETE /wireless/network.bin');v.call('FV_DELETE /wireless');tcp.close();tcp=None
        except Exception as exc:result['error']=repr(exc);save();raise
        finally:
            if tcp:tcp.close()
            try:
                if original and added:
                    run(['netsh','wlan','connect',f'name={original}',f'interface={adapter}']);time.sleep(5);current=run(['netsh','wlan','show','interfaces']).stdout;check('original_network_restored',bool(re.search(r'^\s*Profile\s*:\s*'+re.escape(original)+r'\s*$',current,re.M)));run(['netsh','wlan','delete','profile',f'name={profile}',f'interface={adapter}'])
                if path:path.unlink(missing_ok=True)
                check('wifi_stopped',usb.request('STOP wifi')['ok'])
                if original_ssid:check('ssid_restored',usb.request('NETCONFIG '+original_ssid)['ok'])
                before=usb.request('NETKEY')['data'];check('controlled_restart',usb.request('RESTART')['ok']);time.sleep(2);usb.close();usb=connect(evidence);after=usb.request('NETKEY')['data'];check('rotated_credentials_persist',after==before);result['final_status']=usb.request('STATUS')['data']
            finally:usb.close();save()
if __name__=='__main__':main()
