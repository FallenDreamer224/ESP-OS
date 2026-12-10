"""Opt-in packaged GUI and phone observer; bounded numeric evidence, no credentials."""
from pathlib import Path
import json,time,os,collections,threading,hashlib,sys,psutil

def run(out,acceptance):
 from PySide6.QtWidgets import QApplication
 from PySide6.QtCore import QTimer
 from .main import Window
 from .protocol import Client
 from .shell_ui import open_hardware
 from .runtime import VERSION
 origin=time.monotonic();record={'version':VERSION,'frozen':bool(getattr(sys,'frozen',False)),'role':'Actual packaged GUI/USB; phone actions are not synthesized','tests':[]}
 log=out.with_suffix('.jsonl').open('x',encoding='utf-8');lock=threading.Lock();pending=collections.deque(maxlen=2048);dropped=0;written=0
 def save():out.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
 def event(kind,**data):
  nonlocal dropped
  with lock:
   if len(pending)==pending.maxlen:dropped+=1
   pending.append({'host_ms':(time.monotonic()-origin)*1000,'kind':kind,**data})
 original=Client.request
 def measured(self,command,timeout=None):
  start=time.monotonic();verb=command.partition(' ')[0]
  try:
   result=original(self,command,timeout)
   if verb=='RP_TICK' and isinstance(result.get('data'),dict):
    d=result['data'];ack=command.rsplit(' ',1)[-1];a=d.get('v');row={k:d.get(k) for k in ['f','s','q','x','r','t']}
    if isinstance(a,list) and len(a)==4:row.update(action_id=a[0],action_session=a[1],queue_age_ms=a[3])
    if ',' in ack:
     aid,code=ack.split(',',1)
     if aid.isdigit():row.update(ack_id=int(aid),ack_code=code)
    # Record active ticks and one-second idle samples; never action payloads.
    if row.get('action_id') or row.get('ack_id') or d.get('s') or int(start)!=getattr(self,'_observer_second',0):event('usb_tick',elapsed_ms=(time.monotonic()-start)*1000,**row)
    self._observer_second=int(start)
   return result
  except Exception as exc:event('usb_error',verb=verb,code=getattr(exc,'code',type(exc).__name__));raise
 Client.request=measured
 app=QApplication([]);app.setStyle('Fusion');w=Window();w.show();record['construct_s']=time.monotonic()-origin
 seen=set();last_trace=0;previous=time.monotonic();gaps=[];proc=psutil.Process();proc.cpu_percent();step=0;ready=None;busy_seen=False;fw_done=False;mark=None;reconnect_sent=False
 def check(name,ok):
  record['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save()
  if not ok:event('validation_failed',name=name)
 def firmware(data):
  nonlocal fw_done
  fw_done=True;record['firmware_result']={k:v for k,v in data.items() if k not in ['description','mac']};event('firmware_done',success=data.get('ok',False));save()
 w.worker.firmware_done.connect(firmware)
 def sample():
  nonlocal previous,last_trace,step,ready,busy_seen,mark,reconnect_sent
  now=time.monotonic();gaps.append((now-previous)*1000);previous=now
  v=w.remote_page.agent.view();v.pop('pairing_code',None);v.pop('device',None)
  for a in v.pop('history',[]):
   identity=(a.get('session'),a['id'])
   if identity not in seen:seen.add(identity);event('host_execution',**{k:v for k,v in a.items() if k!='kind'},action_kind=a['kind'])
  fixture=w.remote_page.sandbox;f=None
  if fixture:
   text=fixture.edit.toPlainText();f={'length':len(text),'marker_TEST071':'TEST071' in text,'counts':dict(fixture.counts)}
  trace=w.remote_page.agent.trace.snapshot()
  for e in trace['events']:
   if e['n']>last_trace:event('trace',trace=e)
  last_trace=trace['serial'];trace.pop('events',None)
  with w.remote_page.agent.lock:diag=dict(w.remote_page.agent.device_diagnostics)
  event('sample',online=w.online,frames=w.frames,status=w.current_status,remote=v,fixture=f,diagnostics=diag,host_trace=trace,RSS_bytes=proc.memory_info().rss,CPU_percent=proc.cpu_percent(),firmware_busy=w.worker.firmware_busy)
  marker=out.with_suffix('.marker.json')
  if marker.exists():
   try:
    m=json.loads(marker.read_text());value=m.get('event')
    if value!=mark and value in ['actions','browser_close','phone_wifi_off','USB_unplug','USB_reconnect','local_STOP','fresh_approval','guard_crash']:
     mark=value;event('owner_test_marker',event=value)
   except (OSError,ValueError):pass
  if not acceptance:
   if ready is None:
    if w.online and w.current_status:ready=now;record['USB_ready_s']=now-origin;check('USB_connected',True);check('RemotePC_OFF',not w.remote_page.agent.enabled)
    elif now-origin>25:check('USB_connected',False);finish();w.close();return
   if ready is not None:
    routes=[(0,0),(10,7),(7,9),(8,10),(6,11),(9,12),(11,13),(12,14),(13,6)]
    if step<len(routes):
     row,page=routes[step];w.nav.setCurrentRow(row);check('route_'+str(row),w.pages.currentIndex()==page);step+=1
    elif step==len(routes):
     open_hardware(w);check('actual_System_Center',str(w.current_status['tasks']) in w.system_details.toPlainText());w.firmware_page.start('detect');step+=1
    elif w.worker.firmware_busy:busy_seen=True
    elif fw_done and not reconnect_sent:
     check('Firmware_Hub_actual_detect',bool(record.get('firmware_result',{}).get('ok')));w.worker.submit(('connect',None));reconnect_sent=True
    elif fw_done and w.online:
     record['firmware_exclusive_observed']=busy_seen;check('firmware_detect_and_USB_reconnect',True);check('final_control_OFF',not w.remote_page.agent.enabled);record['final']=w.current_status;finish();w.close()
   if now-origin>75:check('bounded_UI_flow',False);finish();w.close()
 def flush():
  nonlocal written
  with lock:rows=list(pending);pending.clear()
  for row in rows:
   line=json.dumps(row,ensure_ascii=True)+'\n'
   if written+len(line)<=64*1024*1024:log.write(line);written+=len(line)
  log.flush()
 frame_previous=time.monotonic();frame_gaps=[]
 def frame_probe():
  nonlocal frame_previous
  now=time.monotonic();frame_gaps.append((now-frame_previous)*1000);frame_previous=now
 probe=QTimer();probe.timeout.connect(frame_probe);probe.start(20)
 finished=False
 def finish():
  nonlocal finished
  if finished:return
  finished=True;timer.stop();writer.stop();probe.stop();record.update(duration_s=time.monotonic()-origin,qt_max_sample_gap_ms=max(gaps,default=0),qt_max_20ms_heartbeat_gap_ms=max(frame_gaps,default=0),ring_overwrites=dropped,bytes_written=written,final_online=w.online,final_control_OFF=not w.remote_page.agent.enabled);event('closed');flush();save();log.close()
 timer=QTimer();timer.timeout.connect(sample);timer.start(500);writer=QTimer();writer.timeout.connect(flush);writer.start(200)
 app.aboutToQuit.connect(finish);w.worker.submit(('connect',None));save();app.exec()
