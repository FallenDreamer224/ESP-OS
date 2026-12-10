"""Visible native Remote PC acceptance with bounded, payload-free host timing evidence."""
import argparse,collections,hashlib,json,sys,threading,time
from pathlib import Path
ROOT=Path(r'C:\Users\yev\Documents\ESP-OS');sys.path.insert(0,str(ROOT))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from desktop.protocol import Client
from desktop.main import Window

parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--label',required=True);a=parser.parse_args()
if not a.label.isascii() or not a.label.replace('-','').isalnum() or len(a.label)>20:raise ValueError('Fresh short label required')
folder=ROOT/'data/phase07/repair071'/a.label;folder.mkdir(parents=True,exist_ok=True)
if (folder/'host.jsonl').exists():raise RuntimeError('Preserve previous acceptance evidence')
origin=time.monotonic_ns();pending=collections.deque(maxlen=512);lock=threading.Lock();dropped=0;written=0;limit=16*1024*1024
def now():return (time.monotonic_ns()-origin)/1e6
def event(row):
 global dropped
 with lock:
  if len(pending)==pending.maxlen:dropped+=1
  pending.append({'host_ms':now(),**row})
request=Client.request
def measured(self,command,timeout=None):
 start=now();verb=command.partition(' ')[0];row={'kind':'usb','verb':verb,'started_ms':start}
 # Never store arguments, host keys, pairing codes, tokens, typed text or paths.
 if verb=='RP_TICK':
  ack=command.rsplit(' ',1)[-1]
  if ',' in ack:
   id_,code=ack.split(',',1)
   if id_.isdigit():row.update(ack_id=int(id_),ack_code=code)
 try:
  result=request(self,command,timeout);row.update(usb_sequence=self.sequence,code=result.get('code'))
  data=result.get('data')
  if verb=='RP_TICK' and isinstance(data,dict):
   row.update(flags=data.get('f'),session=data.get('s'),queued=data.get('q'),last_ack=data.get('x'),reason=data.get('r'),device_grant_remaining_ms=data.get('t'))
   action=data.get('v')
   if isinstance(action,list) and len(action)==4:row.update(action_id=action[0],action_session=action[1],device_queue_age_ms=action[3])
  return result
 except Exception as exc:row['error']=getattr(exc,'code',type(exc).__name__);raise
 finally:row['elapsed_ms']=now()-start;event(row)
Client.request=measured
log=(folder/'host.jsonl').open('w',encoding='utf-8')
manifest={'role':'Actual physical USB and visible Windows production agent; passive request timing wrapper, no synthetic ACKs or injected test actions','label':a.label,'clock':'host monotonic_ns relative ms; no subtraction from device/browser clocks','observer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'firmware_manifest':json.loads((ROOT/'builds/core/sha256.json').read_text()),'host_sources':{str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'desktop').glob('*.py')},'record_cap_bytes':limit,'ring_capacity':512,'browser_family_owner_report':'Chrome on iPhone 12 Pro','status':'observing'}
(folder/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
app=QApplication(sys.argv);app.setStyle('Fusion');window=Window();window.show();last_sample=0;seen=set();last_trace=0;last_metrics=0
def sample():
 global last_sample,last_trace,last_metrics
 if now()-last_sample<500:return
 last_sample=now();v=window.remote_page.agent.view();v.pop('pairing_code',None)
 if v['device'].get('action'):v['device']['action']={**v['device']['action'],'payload':'<redacted>'}
 for item in v['history']:
  identity=(item.get('session',v['session']),item['id'])
  if identity not in seen:
   seen.add(identity);event({**item,'action_kind':item['kind'],'kind':'host_execution_observed','session':item.get('session',v['session'])})
 # Execution rows above preserve each event; avoid copying the whole history
 # into every 500ms snapshot and exhausting the bounded log during acceptance.
 v['history']=[]
 # IDs are bounded by observed action count during this finite acceptance run.
 if len(seen)>20000:seen.clear()
 sandbox=window.remote_page.sandbox
 fixture=None
 if sandbox:
  text=sandbox.edit.toPlainText();fixture={'text_length':len(text),'marker_TEST071_present':'TEST071' in text,'counts':dict(sandbox.counts)}
 if hasattr(window.remote_page.agent,'trace'):
  trace=window.remote_page.agent.trace.snapshot()
  for entry in trace['events']:
   if entry['n']>last_trace:event({'kind':'host_trace','trace':entry})
  last_trace=trace['serial']
  if now()-last_metrics>=1000:
   last_metrics=now();trace.pop('events',None)
   with window.remote_page.agent.lock:device=dict(window.remote_page.agent.device_diagnostics)
   event({'kind':'pipeline_metrics','host_trace_origin_offset_us':(window.remote_page.agent.trace.origin-origin)//1000,'host':trace,'device':device})
 event({'kind':'native_snapshot','online':window.online,'gui_frames':window.frames,'remote':v,'http':dict(window.worker.remote_http),'hardware':getattr(window,'current_status',{}),'fixture':fixture})
def flush():
 global written
 with lock:batch=list(pending);pending.clear()
 for row in batch:
  data=json.dumps(row,ensure_ascii=True)+'\n'
  if written+len(data)>limit:continue
  log.write(data);written+=len(data)
 log.flush()
def finish():
 sample();event({'kind':'observer_closed','ring_overwrites':dropped,'bytes_written':written});flush();log.close();manifest['status']='closed';manifest['ring_overwrites']=dropped;(folder/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
timer=QTimer();timer.timeout.connect(sample);timer.start(100)
writer=QTimer();writer.timeout.connect(flush);writer.start(200)
app.aboutToQuit.connect(finish);sys.exit(app.exec())
