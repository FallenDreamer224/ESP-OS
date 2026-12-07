"""ESP32-authoritative coordination and private host/ComfyUI reconciliation."""
import hashlib,json,time,uuid
from pathlib import Path
import websocket
from .comfy_bridge import Comfy,ComfyError,Journal

class Coordinator:
 def __init__(self,device,backend,root):
  self.device=device;self.backend=backend;self.journal=Journal(root);p=Path(root)/'owner.txt'
  if not p.exists():p.write_text(uuid.uuid4().hex,encoding='ascii')
  self.owner=p.read_text(encoding='ascii').strip()
  if len(self.owner)!=32 or any(c not in '0123456789abcdef' for c in self.owner):raise ValueError('Invalid private coordination capability')
 def bind(self):
  self.device('START image-ai',allowed=('OK','E_STATE'));self.device('IA_BIND '+self.owner)
 def create(self,configuration,retain=True):
  self.backend.workflow(configuration);self.bind();row=self.journal.add(configuration,retain)
  c=configuration;answer=self.device('IA_NEW '+row['reference']+f" {c['width']},{c['height']},{c['steps']},{c['batch']},{c['seed']},600")
  row.update(device_id=answer['id'],epoch=answer['epoch'],state='queued');self.journal.save();return row
 def state(self,row):
  actual=self.device('IA_STATUS '+str(row['device_id']))
  if actual.get('reference')!=row['reference']:raise ComfyError('Device job identity changed after restart; reconcile history before an explicit new retry')
  return actual
 def execute(self,row,configuration,notify=lambda x:None,cancel=lambda:False,resume=False,targeted_cancel=False):
  self.bind();self.state(row);workflow=self.backend.workflow(configuration);jid=row['device_id'];self.device('IA_BACKEND ON');started=time.monotonic();socket=None
  try:
   socket=websocket.create_connection(self.backend.address.replace('http://','ws://')+'/ws?clientId='+row['reference'],timeout=.2,http_no_proxy=['*'])
   if resume:
    if not row.get('backend_id'):raise ComfyError('Uncertain submission has no acknowledged backend ID; review queue/history before an explicit new retry')
    actual=self.state(row)
    if actual['state']=='interrupted':self.device(f"IA_RECON {jid} "+row['backend_id'])
    elif actual['state']=='queued':self.device(f"IA_STATE {jid} submitted:"+row['backend_id'])
    elif actual['state'] not in ['submitted','running']:raise ComfyError('Device job is not reconcilable')
   else:
    if row['state']!='queued' or row.get('backend_id'):raise ComfyError('Duplicate/uncertain submission refused; reconcile the existing job')
    row['state']='submitting_uncertain';self.journal.save()
    ack=self.backend.submit(workflow,row['reference']);row.update(backend_id=ack['prompt_id'],state='submitted',submitted=time.time());self.journal.save();self.device(f"IA_STATE {jid} submitted:"+row['backend_id'])
   prompt=row['backend_id'];next_poll=0;last_backend=0;running=self.state(row)['state']=='running';cancel_sent=False;progress=None
   while time.monotonic()-started<1800:
    now=time.monotonic()
    if cancel() and not cancel_sent:
     actual=self.state(row)
     if actual['state'] in ['queued','submitted','running']:self.device(f'IA_CANCEL {jid}')
     removed=self.backend.cancel_pending(prompt)
     if not removed:
      if not targeted_cancel:raise ComfyError('Running cancellation requires verified per-prompt backend support; no global interruption sent')
      self.backend.interrupt(prompt,True)
     cancel_sent=True
    try:
     raw=socket.recv()
     if isinstance(raw,str):
      event=json.loads(raw);data=event.get('data',{})
      if data.get('prompt_id')==prompt:
       if event['type']=='progress' and isinstance(data.get('value'),int) and isinstance(data.get('max'),int):progress={'done':data['value'],'total':data['max'],'node':data.get('node')}
       if event['type']=='execution_start' and not running:self.device(f'IA_STATE {jid} running');running=True
    except websocket.WebSocketTimeoutException:pass
    except (websocket.WebSocketConnectionClosedException,OSError):
     # History remains authoritative if event transport drops; never fabricate progress.
     progress=None;time.sleep(.2)
    if now<next_poll:continue
    next_poll=now+.5
    if now-last_backend>5:self.device('IA_BACKEND ON');last_backend=now
    history=self.backend.history(prompt);queue=self.backend.queue();in_running=any(x[1]==prompt for x in queue.get('queue_running',[]));in_pending=any(x[1]==prompt for x in queue.get('queue_pending',[]))
    if in_running and not running:self.device(f'IA_STATE {jid} running');running=True
    if progress and running:self.device(f"IA_PROGRESS {jid} {progress['done']},{progress['total']}")
    notify({'reference':row['reference'],'device_id':jid,'backend_id':prompt,'state':'running' if running else 'submitted','progress':progress,'elapsed_seconds':now-started,'device':self.state(row)})
    if history:
     status=history.get('status',{});messages=status.get('messages',[]);row['backend_messages']=[{'type':m[0],'timestamp':m[1].get('timestamp')} for m in messages if isinstance(m,list) and len(m)>1 and isinstance(m[1],dict)]
     timestamps=[m['timestamp'] for m in row['backend_messages'] if isinstance(m.get('timestamp'),(int,float))]
     if len(timestamps)>1:row['backend_event_elapsed_seconds']=(max(timestamps)-min(timestamps))/1000
     if status.get('status_str')=='error':
      interrupted=any(m[0]=='execution_interrupted' for m in messages)
      if interrupted and cancel_sent:self.device(f'IA_STATE {jid} cancelled');row['state']='cancelled';row['elapsed_seconds']=time.monotonic()-started;self.journal.save();return row
      errors=[m[1] for m in messages if m[0]=='execution_error' and isinstance(m[1],dict)];error=errors[-1] if errors else {};row['backend_error']={k:str(error.get(k,''))[:120] for k in ['node_id','exception_type']};self.device(f'IA_STATE {jid} failed:backend_execution_error');row['state']='failed';self.journal.save();raise ComfyError('Backend execution failed: '+str(row['backend_error'])+'; no automatic retry')
     images=[image for node in history.get('outputs',{}).values() for image in node.get('images',[]) if image.get('type')=='output']
     if status.get('completed') and images:
      if len(images)!=1:raise ComfyError('Single-image workflow returned an unexpected number of outputs')
      target=self.journal.root/(row['reference']+'.png');output=self.backend.output(images[0],target)
      if (output['width'],output['height'])!=(configuration['width'],configuration['height']):raise ComfyError('Backend output dimensions differ from submitted settings')
      row.update(outputs=[output],elapsed_seconds=time.monotonic()-started,finished=time.time(),state='completed');self.device(f"IA_STATE {jid} completed:"+output['sha256']);self.journal.save();notify({'state':'completed','row':row,'device':self.state(row)});return row
    if cancel_sent and not in_running and not in_pending and not history:
     self.device(f'IA_STATE {jid} cancelled');row['state']='cancelled';self.journal.save();return row
   raise ComfyError('Generation deadline exceeded; reconcile the existing prompt before any retry')
  except Exception:
   if row['state'] not in ['failed','completed','cancelled']:
    row['state']='interrupted' if row.get('backend_id') else 'submitting_uncertain';self.journal.save()
    try:self.device('IA_BACKEND OFF');self.device(f'IA_STATE {jid} interrupted:host_or_backend_lost')
    except Exception:pass
   raise
  finally:
   if socket:socket.close()
