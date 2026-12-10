"""Volatile local consent, independent lease watchdog, and serialized approved actions."""
import collections,json,os,queue,secrets,subprocess,threading,time
from pathlib import Path
import psutil
from .remote_actions import validate,ActionError
from .remote_wire import decode_tick
from .remote_diagnostics import RemoteTrace,decode_diagnostics
from .remote_windows import WindowsInput,audio
from .protocol import SerialTransport,ProtocolError

class HostAgent:
 def __init__(self,adapter=None,monitor=True):
  self.adapter=adapter or WindowsInput();self.lock=threading.RLock();self.enabled=False;self.key=None;self.device_enabled=False;self.session=0;self.permissions=0;self.ceiling=0;self.expires=0;self.contact=0;self.generation=0;self.last_id=0;self.snapshot={};self.pairing_code='';self.reason='Disabled by default';self.actions=queue.Queue(8);self.done=queue.Queue(8);self.history=collections.deque(maxlen=64);self.samples=[-1]*12;self.running=True;self.next_telem=0;self.next_full=0;self.fast=False;self.stop_input=threading.Event();self.adapter.cancelled=self.stop_input.is_set;self.input_lock=threading.Lock();self.release_pending=False;self.release_ready=threading.Event();self.release_ready.set();self.trace=RemoteTrace();self.last_service=0;self.last_safety=time.monotonic();self.terminal_ack=None;self.diagnostic_capable=False;self.next_diag=0;self.device_diagnostics={}
  self.thread=threading.Thread(target=self.run,name='ESP-OS-approved-input',daemon=True);self.thread.start();self.safety_thread=threading.Thread(target=self.safety,name='ESP-OS-contact-watchdog',daemon=True);self.safety_thread.start();self.monitor=threading.Thread(target=self.measure,name='ESP-OS-host-metrics',daemon=True);self.monitor.start() if monitor else None
 def _clear(self):
  for q in [self.actions,self.done]:
   while True:
    try:q.get_nowait()
    except queue.Empty:break
 def _release_if_idle(self):
  if not self.input_lock.acquire(blocking=False):return False
  try:
   with self.lock:pending=self.release_pending
   if not pending:return True
   try:self.adapter.release()
   except Exception:
    with self.lock:self.reason+='; release API error'
    return False
   with self.lock:
    self.release_pending=False;self.release_ready.set()
   self.trace.add('release_complete');return True
  finally:self.input_lock.release()
 def disable(self,reason='Local emergency stop',*,expected_generation=None,expected_contact=None,terminal_ack=None):
  # Conditional watchdog decisions recheck identity/contact before revocation.
  if expected_generation is None:self.stop_input.set()
  with self.lock:
   if expected_generation is not None and (not self.enabled or self.generation!=expected_generation or expected_contact is not None and self.contact!=expected_contact):return False
   self.stop_input.set();self.terminal_ack=terminal_ack
   self.enabled=False;self.session=self.permissions=0;self.generation+=1;self.pairing_code='';self.reason=reason;self._clear();self.release_pending=True;self.release_ready.clear();generation=self.generation
  self.trace.add('revoked',generation=generation)
  if hasattr(self.adapter,'guard') and hasattr(self.adapter.guard,'request_stop'):self.adapter.guard.request_stop()
  self._release_if_idle();return True
 def disconnected(self):
  self.disable('USB unavailable — fresh local enable and approval required')
  with self.lock:self.key=None;self.device_enabled=False;self.snapshot={}
 def reserve(self,permissions):
  if type(permissions)!=int or permissions<1 or permissions>63:raise ActionError('E_PERMISSION')
  with self.lock:
   if self.device_enabled:raise ActionError('E_BUSY') # Finish old-key teardown before assigning a fresh key.
  self.disable('Waiting for device enable')
  if not self.release_ready.is_set():raise ActionError('E_BUSY')
  with self.lock:
   self.enabled=True;self.stop_input.clear();self.key=secrets.token_hex(16);self.ceiling=permissions;self.contact=time.monotonic();self.last_id=0;self.snapshot={};self.device_diagnostics={};self.next_full=self.next_telem=self.next_diag=0
   if permissions&11 and hasattr(self.adapter,'guard'):self.adapter.guard.start()
   return self.key
 def view(self):
  with self.lock:return {'enabled':self.enabled,'session':self.session,'permissions':self.permissions,'pairing_code':self.pairing_code,'reason':self.reason,'device':dict(self.snapshot),'host':list(self.samples),'history':list(self.history),'held_keys':len(self.adapter.keys),'held_buttons':len(self.adapter.buttons),'release_pending':self.release_pending}
 def request(self,client,command,allowed=('OK',)):
  if not isinstance(client.transport,SerialTransport):raise ActionError('E_USB_ONLY')
  started=time.monotonic_ns();code='E_EXEC'
  try:
   value=client.request(command,timeout=.7);code=value['code']
   if code not in allowed:raise ProtocolError(code,command.split()[0])
   return value['data']
  finally:
   elapsed=(time.monotonic_ns()-started)//1000;self.trace.measure('usb_rtt',elapsed);self.trace.add('usb',verb=command.split()[0],code=code,elapsed_us=elapsed)
 def control(self,client,operation,args):
  if operation=='enable':
   with self.lock:
    key=self.key;caps=self.ceiling
    if not self.enabled or key!=args['key']:return
   self.fast='remote_tick' in getattr(client,'handshake',{}).get('capabilities',[])
   self.diagnostic_capable='remote_diag' in getattr(client,'handshake',{}).get('capabilities',[])
   self.request(client,'START wifi',('OK','E_STATE'));self.request(client,'START remote-pc',('OK','E_STATE'));result=self.request(client,f'RP_ENABLE {key} {caps},300')
   with self.lock:
    self.device_enabled=True
    if self.enabled and self.key==key:self.contact=time.monotonic();self.pairing_code=result['pairing_code'];self.reason='Pairing code expires in 60 seconds; approve the matching pending request locally'
  elif operation=='approve':
   with self.lock:
    key=self.key;pending=self.snapshot.get('pending');caps=self.ceiling
    if not self.enabled or not pending or pending!=args['pending']:raise ActionError('E_EXPIRED')
   if caps&11 and hasattr(self.adapter,'guard'):self.adapter.guard.wait_ready()
   result=self.request(client,f'RP_ALLOW {key} {pending},{caps},300')
   with self.lock:
    if not self.enabled or self.key!=key:return
    self.session=result['session'];self.permissions=caps;self.expires=time.monotonic()+result['ttl'];self.contact=time.monotonic();self.last_id=0;self.reason='REMOTE CONTROL ACTIVE — locally approved';self.pairing_code=''
  else:raise ActionError('E_INPUT')
 def service(self,client):
  with self.lock:key=self.key;enabled=self.enabled;device_enabled=self.device_enabled
  if not key or not device_enabled:return
  if not enabled:
   with self.lock:terminal=self.terminal_ack;self.terminal_ack=None
   acknowledged=False
   try:
    if terminal:
     try:
      self.request(client,f"RP_ACK {key} {terminal['id']},{terminal['code']}");acknowledged=True
     except ProtocolError as exc:
      if exc.code not in ['E_STATE','E_OWNER','E_EXPIRED','E_SERVICE']:raise
    if not acknowledged:self.request(client,'RP_REVOKE '+key,('OK','E_OWNER','E_EXPIRED','E_SERVICE'))
    if self.diagnostic_capable:self.read_diagnostics(client)
   finally:
    with self.lock:self.device_enabled=False;self.key=None
   return
  now=time.monotonic()
  if self.last_service:self.trace.measure('poll_gap',(now-self.last_service)*1e6)
  self.last_service=now
  completed=None
  if self.fast:
   try:completed=self.done.get_nowait()
   except queue.Empty:pass
   ack=f"{completed['id']},{completed['code']}" if completed else '-'
   data=decode_tick(self.request(client,'RP_TICK '+key+' '+ack))
  else:data=self.request(client,'RP_POLL '+key)
  with self.lock:
   if not self.enabled or key!=self.key:return
   self.contact=time.monotonic();self.snapshot={**self.snapshot,**data}
   if not data['enabled'] or self.session and (not data['active'] or data['session']!=self.session) or data['active'] and not self.session:
    self.disable(data.get('reason','Authorization lost'));return
   if data['active'] and data['permissions']!=self.permissions:self.disable('Permission mismatch');return
   action=data.get('action')
   if action:
    if type(action.get('id'))!=int or action['id']<=self.last_id or action.get('session')!=self.session or not self.session or not 0<=action.get('age_ms',99999)<=750:self.disable('Stale or replayed action');return
    validate(action['payload'],self.permissions);self.last_id=action['id'];action={**action,'host_received_at':time.monotonic()};self.trace.add('host_received',id=action['id'],session=action['session'],age_ms=action['age_ms'],q=self.actions.qsize())
    try:self.actions.put_nowait((self.generation,action))
    except queue.Full:self.disable('Host action queue full');return
  if not self.fast:
   try:completed=self.done.get_nowait()
   except queue.Empty:completed=None
   if completed:self.request(client,f"RP_ACK {key} {completed['id']},{completed['code']}")
  if self.fast and time.monotonic()>=self.next_full:
   full=self.request(client,'RP_STATUS')
   with self.lock:
    self.snapshot.update({k:full[k] for k in ['capacity','queue_bytes','accepted','aggregated','dropped','acked','heap','minimum','largest','stack'] if k in full})
   self.next_full=time.monotonic()+2
   return # One optional detail operation per tick; ACK/presence get another turn.
  if time.monotonic()>=self.next_telem:
   with self.lock:sample=list(self.samples)
   self.request(client,'RP_TELEM '+key+' '+','.join(str(v) for v in sample));self.next_telem=time.monotonic()+2
   return
  if self.diagnostic_capable and time.monotonic()>=self.next_diag:
   self.read_diagnostics(client);self.next_diag=time.monotonic()+1
 def read_diagnostics(self,client):
  value=self.request(client,'RP_DIAG',('OK','E_SERVICE'))
  if value:
   decoded=decode_diagnostics(value)
   with self.lock:self.device_diagnostics=decoded
 def safety(self):
  while self.running:
   now=time.monotonic();self.trace.measure('safety_gap',(now-self.last_safety)*1e6);self.last_safety=now
   with self.lock:
    enabled=self.enabled;device=self.device_enabled;contact=self.contact;session=self.session;expires=self.expires;generation=self.generation
   reason=None;expected_contact=None
   if enabled and device and now-contact>1.2:reason='local_USB_lease_expired';expected_contact=contact
   elif enabled and session and now>=expires:reason='grant_expired'
   elif enabled and hasattr(self.adapter,'guard') and self.adapter.guard.failed():reason='Visible input release guard stopped'
   held=self.adapter.held_since
   if not reason and held and now-held>(.75 if self.adapter.keys else 2.):reason='Maximum held-control duration reached'
   if not reason and held and hasattr(self.adapter,'target'):
    try:self.adapter.target()
    except Exception:reason='Approved foreground window lost while controls held'
   if reason:self.disable(reason,expected_generation=generation,expected_contact=expected_contact)
   time.sleep(.02)
 def run(self):
  while self.running:
   self._release_if_idle()
   try:item=self.actions.get(timeout=.03)
   except queue.Empty:continue
   generation,action=item;kind='rejected';code='OK'
   with self.input_lock:
    started=time.monotonic()
    try:
     with self.lock:
      if not self.enabled or not self.session or generation!=self.generation or action['session']!=self.session:raise ActionError('E_EXPIRED')
      permissions=self.permissions
     waited=max(0,started-action.get('host_received_at',started));self.trace.measure('host_queue',waited*1e6)
     if action.get('age_ms',0)+waited*1000>750:raise ActionError('E_EXPIRED')
     kind,args=validate(action['payload'],permissions);self.adapter.perform(kind,args)
    except ActionError as ex:code=ex.code
    except Exception as ex:code='E_FAILSAFE' if type(ex).__name__=='FailSafeException' else 'E_EXEC'
    elapsed=(time.monotonic()-started)*1000
    with self.lock:
     self.history.append({'id':action['id'],'session':action['session'],'kind':kind,'code':code,'host_execution_ms':elapsed,'target_reason':getattr(self.adapter,'target_failure',0),'button':args if kind in ['click','double','mdown','mup'] and args in ['left','right','middle'] else None})
     current=self.enabled and generation==self.generation and action['session']==self.session
    self.trace.measure('execution',elapsed*1000);self.trace.add('host_executed',id=action['id'],session=action['session'],code=code,elapsed_us=elapsed*1000)
   if current:
    if code!='OK':
     self.disable(code,expected_generation=generation,terminal_ack={'id':action['id'],'code':code})
    else:
     with self.lock:
      if self.enabled and generation==self.generation:
       try:self.done.put_nowait({'id':action['id'],'code':code})
       except queue.Full:self.disable('Acknowledgment queue full')
   self._release_if_idle()
 def measure(self):
  process=psutil.Process();process.cpu_percent(None);psutil.cpu_percent(None)
  while self.running:
   try:
    memory=psutil.virtual_memory();disk=psutil.disk_usage(os.environ.get('SystemDrive','C:')+'\\');battery=psutil.sensors_battery();gpu=[-1,-1,-1];tool=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32/nvidia-smi.exe'
    if tool.is_file():
     try:
      result=subprocess.check_output([str(tool),'--query-gpu=utilization.gpu,memory.used,memory.total','--format=csv,noheader,nounits'],text=True,timeout=2,creationflags=subprocess.CREATE_NO_WINDOW);gpu=[int(v.strip()) for v in result.splitlines()[0].split(',')]
     except (OSError,ValueError,subprocess.SubprocessError):pass
    try:volume=round(audio()['level']*100)
    except Exception:volume=-1
    sample=[round(psutil.cpu_percent(None)*10),memory.used//1048576,memory.available//1048576,round(disk.percent*10),int(time.time()-psutil.boot_time()),round(battery.percent) if battery else -1,*gpu,volume,round(process.cpu_percent(None)*10),process.memory_info().rss//1048576]
    with self.lock:self.samples=sample
   except (OSError,psutil.Error):pass
   for _ in range(10):
    if not self.running:break
    time.sleep(.1)
 def shutdown(self):self.disable('Agent shut down');self.running=False;self.thread.join(.5);self.safety_thread.join(.5);self.monitor.join(2.5) if self.monitor.is_alive() else None
