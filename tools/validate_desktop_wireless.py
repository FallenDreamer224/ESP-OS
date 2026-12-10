"""Physical desktop USB-to-TCP transfer and automatic reconnection acceptance."""

if __name__ == '__main__':
    from network_policy import block_laptop_wifi_changes
    block_laptop_wifi_changes()

import hashlib,json,re,subprocess,sys,tempfile,threading,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from desktop.main import Window
from validate_core import connect
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'data/phase03'
def main():
 result={'tests':[],'jobs':[],'progress':[],'timer_ms':[]};key={};state=0;join_done=threading.Event();failure=[];original=None;adapter=None;added=False;usb=None;online_seen=False;started=time.monotonic();last=started;thread=None
 profile='ESP-OS-Desktop-TCP-Phase03';local=DATA/'desktop-tcp.txt';out=DATA/'desktop-tcp-down.txt';local.write_text('ESP OS desktop TCP streaming validation.\n'*12,encoding='utf-8')
 def save():(DATA/'desktop-wireless.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
 def check(n,ok):
  result['tests'].append({'name':n,'status':'passed' if ok else 'failed'});save();print(n,ok,flush=True)
  if not ok:raise AssertionError(n)
 def run(args):
  p=subprocess.run(args,capture_output=True,text=True,errors='replace',timeout=30)
  if p.returncode:raise RuntimeError('Network command failed: '+str(args[:3]))
  return p.stdout
 def join(first):
  nonlocal original,adapter,added
  try:
   if first:
    info=run(['netsh','wlan','show','interfaces']);original=re.search(r'^\s*Profile\s*:\s*(.+)$',info,re.M).group(1).strip();adapter=re.search(r'^\s*Name\s*:\s*(.+)$',info,re.M).group(1).strip();assert profile not in run(['netsh','wlan','show','profiles'])
    xml=f'''<?xml version="1.0"?><WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1"><name>{profile}</name><SSIDConfig><SSID><name>{key['ssid']}</name></SSID></SSIDConfig><connectionType>ESS</connectionType><connectionMode>manual</connectionMode><MSM><security><authEncryption><authentication>WPA2PSK</authentication><encryption>AES</encryption><useOneX>false</useOneX></authEncryption><sharedKey><keyType>passPhrase</keyType><protected>false</protected><keyMaterial>{key['password']}</keyMaterial></sharedKey></security></MSM></WLANProfile>'''
    with tempfile.TemporaryDirectory(prefix='esp-desktop-wlan-') as folder:
     p=Path(folder)/'network.xml';p.write_text(xml);run(['netsh','wlan','add','profile',f'filename={p}',f'interface={adapter}','user=current']);added=True
   run(['netsh','wlan','connect',f'name={profile}',f'interface={adapter}']);time.sleep(5)
  except Exception as exc:failure.append(str(exc))
  finally:join_done.set()
 app=QApplication(sys.argv);app.setStyle('Fusion');w=Window();w.show();w.worker.secrets.connect(lambda data:key.update(data));w.worker.vault_result.connect(lambda op,p:result['jobs'].append({'operation':op,'value':p['value']}));w.worker.transfer_progress.connect(lambda d:result['progress'].append(d));responses=[];w.worker.response.connect(lambda cmd,r:responses.append((cmd,r)))
 def finish():w.close();app.quit()
 def tick():
  nonlocal state,thread,usb,last
  now=time.monotonic();result['timer_ms'].append((now-last)*1000);last=now
  try:
   if now-started>100:raise TimeoutError('Desktop TCP test deadline')
   if failure:raise RuntimeError(failure[0])
   if state==0:w.worker.submit(('connect',None));state=1
   elif state==1 and w.online and w.current_status:
    check('desktop_usb_provisioning',w.current_status['firmware']=='0.3.0');w.request('START filevault');w.request('START wifi');w.request('NETKEY');state=2
   elif state==2 and key and w.current_status.get('wifi'):
    thread=threading.Thread(target=join,args=(True,),daemon=True);thread.start();state=3
   elif state==3 and join_done.is_set():
    w.worker.submit(('connect_tcp','192.168.4.1',key['token']));state=4
   elif state==4 and w.online and w.device.text().startswith('TCP') and w.current_status.get('wifi'):
    check('desktop_authenticated_tcp_connected',True);w.nav.setCurrentRow(10);w.vault_page.refresh();w.vault_page.job('upload',{'local':str(local),'path':'/desktop-tcp.txt','replace':False});state=5
   elif state==5 and any(j['operation']=='upload' for j in result['jobs']):
    check('desktop_tcp_upload_complete',True);w.vault_page.job('download',{'path':'/desktop-tcp.txt','local':str(out),'replace':True});state=6
   elif state==6 and any(j['operation']=='download' for j in result['jobs']):
    check('desktop_tcp_download_sha256',hashlib.sha256(local.read_bytes()).digest()==hashlib.sha256(out.read_bytes()).digest());check('native_event_loop_responsive_during_tcp',max(result['timer_ms'][3:])<1000);check('tcp_queue_progress_real',bool(result['progress']));w.request('FV_DELETE /desktop-tcp.txt');state=7
   elif state==7 and any(cmd=='FV_DELETE /desktop-tcp.txt' and r['ok'] for cmd,r in responses):
    usb=connect(None);check('stop_ap_for_reconnection',usb.request('STOP wifi')['ok']);state=8
   elif state==8 and not w.online:
    check('tcp_disconnect_clears_cards',all(label.text()=='—' for label in w.values.values()));check('restart_ap_for_reconnection',usb.request('START wifi')['ok']);usb.close();usb=None;join_done.clear();thread=threading.Thread(target=join,args=(False,),daemon=True);thread.start();state=9
   elif state==9 and join_done.is_set() and w.online and w.device.text().startswith('TCP') and w.current_status:
    check('desktop_tcp_automatic_reconnection',True);w.request('NETKEY');state=10
   elif state==10 and any(cmd=='NETKEY' and r['code']=='E_USB_ONLY' for cmd,r in responses):
    check('desktop_tcp_provisioning_denied',True);result['duration']=now-started;result['final_status']=w.current_status;save();state=11;finish()
  except Exception as exc:result['error']=repr(exc);save();state=11;finish()
 w.worker.submit(('connect',None));timer=QTimer();timer.timeout.connect(tick);timer.start(100)
 try:app.exec()
 finally:
  if thread:thread.join(35)
  if usb:usb.close()
  if original and added:
   run(['netsh','wlan','connect',f'name={original}',f'interface={adapter}']);time.sleep(5);current=run(['netsh','wlan','show','interfaces']);check('desktop_test_original_network_restored',bool(re.search(r'^\s*Profile\s*:\s*'+re.escape(original)+r'\s*$',current,re.M)));run(['netsh','wlan','delete','profile',f'name={profile}',f'interface={adapter}'])
  c=connect(None);check('desktop_test_wifi_stopped',c.request('STOP wifi')['ok']);c.close();save()
 return int('error' in result or any(t['status']=='failed' for t in result['tests']))
if __name__=='__main__':sys.exit(main())
