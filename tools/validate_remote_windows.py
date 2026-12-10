"""Visible, explicitly scoped physical/Windows input acceptance harness. No private apps receive input."""
from pathlib import Path
import sys,json,time,threading,secrets,requests,statistics,faulthandler
import argparse
r=Path(__file__).resolve().parents[1];sys.path[:0]=[str(r),str(r/'tools')]
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--label',required=True);parser.add_argument('--stream',action='store_true');args=parser.parse_args()
if not args.label.isascii() or not args.label.replace('-','').isalnum() or len(args.label)>16:raise ValueError('Fresh short label required')
_fault=(r/'logs'/('phase07-'+args.label+'-fault.txt')).open('w');faulthandler.enable(file=_fault,all_threads=True)
_progress=(r/'logs'/('phase07-'+args.label+'-progress.txt')).open('w')
def progress(message):_progress.write(message+'\n');_progress.flush()
from PySide6.QtWidgets import QApplication,QPushButton,QLabel,QDialog,QVBoxLayout,QLineEdit
from PySide6.QtCore import QObject,Signal,QTimer,Qt,QEvent,Slot
from desktop.remote_page import Sandbox
from desktop.remote_agent import HostAgent
from desktop.remote_windows import executable,audio,windows,user
from desktop.protocol import SerialTransport
from validate_core import connect
from remote_stream_client import StreamClient
from wlan_phase04 import device_network
d=r/'data/phase07'/args.label;d.mkdir(exist_ok=True);assert not (d/'results.json').exists()
app=QApplication(sys.argv);sandbox=Sandbox();sandbox.setWindowTitle('ESP OS · Scoped Phase 0.7 input validation · '+args.label);sandbox.resize(760,580);sandbox.edit.setContextMenuPolicy(Qt.PreventContextMenu)
start=QPushButton('Run approved tests ONLY in this isolated window');sandbox.layout().addWidget(start);notice=QLabel('No remote control is active. Test input is limited to this window.');sandbox.layout().addWidget(notice)
agent=HostAgent();agent.adapter.approve(int(sandbox.winId()),'sandbox',sandbox=True);web=requests.Session();web.trust_env=False;result={'build':json.loads((r/'builds/core/sha256.json').read_text()),'transport':'served browser WebSocket class' if args.stream else 'legacy HTTP','tests':[],'role':'Actual ESP32 AP/USB and Windows input, scoped to this explicitly approved fixture window','timings_ms':[]};original_audio=None;decoy=None;sequence=0;token='';channel=None
def save():(d/'results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
def check(name,ok,detail=None):result['tests'].append({'name':name,'status':'passed' if ok else 'failed','detail':detail});save();assert ok,name
class Relay(QObject):
 ask=Signal(object)
 @Slot(object)
 def handle(self,call):ui(call)
relay=Relay();retained_calls=[]
def ui(call):
 global decoy
 progress('ui_'+call['op'])
 if call['op']=='focus':sandbox.show();sandbox.raise_();sandbox.activateWindow();sandbox.edit.setFocus()
 elif call['op']=='decoy':
  decoy=QDialog();decoy.setWindowTitle('ESP OS · Unapproved isolated decoy');layout=QVBoxLayout(decoy);decoy.edit=QLineEdit();layout.addWidget(decoy.edit);decoy.show();decoy.activateWindow();decoy.edit.setFocus()
 elif call['op']=='read':call['value']={'text':sandbox.edit.toPlainText(),'counts':dict(sandbox.counts),'decoy_text':decoy.edit.text() if decoy else None}
 elif call['op']=='done':notice.setText(call['text']);start.setEnabled(False)
 call['ready'].set()
relay.ask.connect(relay.handle,Qt.QueuedConnection)
def main_ui(op,**args):
 call={'op':op,'ready':threading.Event(),**args};retained_calls.append(call);relay.ask.emit(call)
 if not call['ready'].wait(2):raise RuntimeError('Fixture UI relay timeout')
 time.sleep(.18)
 return call.get('value')
def drive():
 global sequence,token,original_audio,channel
 c=None;wire_lock=threading.RLock();service_stop=threading.Event();service_pause=threading.Event();service_thread=None
 def attach(client):
  request=client.request
  def serialized(command,timeout=None):
   with wire_lock:return request(command,timeout)
  client.request=serialized
  return client
 def service():
  with wire_lock:
   if c and not service_pause.is_set():agent.service(c)
 def pump():
  while not service_stop.wait(.01):
   if service_pause.is_set():continue
   try:service()
   except Exception as exc:
    agent.disconnected();result.setdefault('service_errors',[]).append(type(exc).__name__);service_pause.set()
 progress('drive_begin')
 try:
  with (d/'serial.jsonl').open('w',encoding='utf-8') as e:
   c=attach(connect(e));service_thread=threading.Thread(target=pump,daemon=True);service_thread.start();progress('USB_connected');c.request('START wifi');credentials=c.request('NETKEY')['data'];progress('network_join_begin')
   with device_network(credentials,result):
    progress('network_join_complete')
    def control(operation,arguments):
     with wire_lock:return agent.control(c,operation,arguments)
    def post(path,body,auth=None):
     result['last_HTTP_path']=path
     return web.post('http://192.168.4.1:7342'+path,data=body,headers={'Origin':'http://192.168.4.1:7342','Content-Type':'text/plain',**({'Authorization':'Bearer '+auth} if auth else {})},timeout=2).json()
    def browse(path,payload=''):
     global sequence
     if args.stream:return channel.request(path,payload)
     sequence+=1;return post(path,str(sequence)+(' '+payload if payload else ''),token)
    def pair(caps=63):
     global sequence,token,channel
     if channel:channel.close();channel=None
     progress('focus_request');main_ui('focus');progress('focus_complete');key=agent.reserve(caps);control('enable',{'key':key});progress('device_enabled');nonce=secrets.token_hex(16);pending=post('/pair',agent.view()['pairing_code']+' '+nonce);check('actual_pending_fixture',pending.get('ok'));service();control('approve',{'pending':pending['pending']});claim=post('/claim',nonce);check('fresh_local_fixture_approval',claim.get('ok'));token=claim['token'];sequence=0
     if args.stream:channel=StreamClient(token)
    def send(payload,expected='OK'):
     began=time.monotonic();q=browse('/action',payload);check('embedded_accept_'+payload.split(':')[0],q.get('ok'),q if not q.get('ok') else None);id=q['id'];end=time.monotonic()+2.5
     while time.monotonic()<end:
      service();history=[x for x in agent.view()['history'] if x['id']==id]
      if history:
       if history[-1]['code']!=expected:raise AssertionError('Host result '+history[-1]['code']+' for '+payload.split(':')[0])
       if expected!='OK' or browse('/status').get('state',{}).get('last_ack')==id:
        result['timings_ms'].append((time.monotonic()-began)*1000);return id
      time.sleep(.02)
     raise AssertionError('Host/embedded ACK deadline')
    pair();send('text:'+('ESP07 é🌱').encode('utf-8').hex());check('actual_Unicode_text_in_scoped_window','ESP07 é🌱' in main_ui('read')['text']);send('key:space');send('key:left');send('key:right');send('key:backspace');send('shortcut:selectall');send('key:end')
    # Pointer remains inside this fixture's interior. The Run button is disabled while tests run.
    for _ in range(3):send('move:0,-64')
    for command in ['click:left','click:right','click:middle','double:left','scroll:-1','hscroll:1','present:start','present:next','present:previous','present:end']:send(command)
    check('real_mouse_and_keyboard_events_observed',main_ui('read')['counts'].get('key_press',0)>5)
    for index in range(100):send('move:'+('1,0' if index%2==0 else '-1,0'))
    check('100_actual_scoped_Windows_movement_actions',True)
    original_audio=audio();send('media:mute');check('actual_mute_state',audio()['muted']);send('media:unmute');check('actual_unmute_state',not audio()['muted']);audio(original_audio);original_audio=None
    send('kdown:shift');check('modifier_is_tracked',bool(agent.adapter.keys));agent.disable('Local emergency-stop fixture');check('emergency_stop_releases_keys',not agent.adapter.keys and not agent.enabled);service()
    pair();send('mdown:left');check('mouse_button_tracked',bool(agent.adapter.buttons));closed=time.monotonic();service_pause.set()
    with wire_lock:c.close()
    while agent.enabled and time.monotonic()-closed<1.6:time.sleep(.02)
    check('real_USB_close_watchdog_release',not agent.enabled and not agent.adapter.buttons,{'seconds':time.monotonic()-closed});agent.disconnected();c=attach(connect(e));service_pause.clear();check('USB_reconnect_does_not_authorize',not c.request('RP_STATUS')['data']['enabled'])
    pair();main_ui('decoy');send('text:585858','E_TARGET');check('unapproved_window_received_no_text',main_ui('read')['decoy_text']=='');check('target_refusal_revokes',not agent.enabled);service()
    pair();c.request('RP_APP '+agent.key+' deadbeef:UnapprovedFixture');send('launch:deadbeef','E_PERMISSION');check('unapproved_application_rejected',not agent.enabled);service()
    pair();row=executable(r'C:\Windows\System32\winver.exe');agent.adapter.apps={'abcdef01':{**row,'name':'WindowsVersion'}};c.request('RP_APP '+agent.key+' abcdef01:WindowsVersion');before={x['hwnd'] for x in windows()};send('launch:abcdef01');deadline=time.monotonic()+2;new=[]
    while time.monotonic()<deadline and not new:
     service();browse('/status');new=[x for x in windows() if x['hwnd'] not in before and Path(x['path']).stem.lower()=='winver'];time.sleep(.1)
    check('approved_harmless_application_launched',bool(new));result['launched_test_windows']=[x['hwnd'] for x in new]
    agent.disable('Tests complete');service();result['final_remote']=c.request('RP_STATUS')['data'];check('final_control_disabled',not result['final_remote']['enabled']);c.request('STOP remote-pc');c.request('STOP wifi');result['final_hardware']=c.request('STATUS')['data'];result['event_counts']=main_ui('read')['counts'];result['history']=agent.view()['history'];result['host_samples']=agent.view()['host'];result['median_action_end_to_end_ms']=statistics.median(result['timings_ms']);save()
   c.close();c=None
  main_ui('done',text='Physical/Windows scoped input tests PASSED. Remote control is disabled.')
 except Exception as ex:
  result['error']=repr(ex);result['agent_failure']=agent.view();result['guard_exit']=agent.adapter.guard.process.poll() if agent.adapter.guard.process else None
  if c:
   try:
    with wire_lock:
     c.evidence=None;result['device_failure']=c.request('RP_STATUS')['data'];result['HTTP_failure']=c.request('RP_HTTP')['data']
   except Exception as status_ex:result['status_error']=type(status_ex).__name__
  save();main_ui('done',text='Test stopped safely: '+type(ex).__name__)
 finally:
  if channel:channel.close();channel=None
  service_stop.set()
  if service_thread:service_thread.join(1.5)
  if original_audio:
   try:audio(original_audio)
   except Exception:pass
  agent.disable('Fixture stopped')
  if c:
   c.evidence=None
   try:service();c.request('STOP remote-pc');c.request('STOP wifi');c.close()
   except Exception:pass
  agent.shutdown();save()
def launch():start.setEnabled(False);sandbox.edit.setFocus();threading.Thread(target=drive,daemon=True).start()
start.clicked.connect(launch);app.aboutToQuit.connect(agent.shutdown);sandbox.show();app.exec()
