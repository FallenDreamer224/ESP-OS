"""Private parent/child pipe for a visible UP-only watchdog; no listener or persistence."""
import os,subprocess,threading,time
from pathlib import Path
from .remote_actions import ActionError
ROOT=Path(__file__).resolve().parents[1]
class ReleaseGuard:
 def __init__(self):self.process=None;self.ready=threading.Event();self.ack=threading.Event();self.expected=0;self.channel={'expected':0,'ack':self.ack};self.write_lock=threading.Lock();self.stop_event=threading.Event();self.started=0
 def start(self):
  self.stop();self.ready=threading.Event();self.ack=threading.Event();self.stop_event=threading.Event();self.started=time.monotonic();self.channel={'expected':0,'ack':self.ack};channel=self.channel;self.process=subprocess.Popen([str(ROOT/'.venv/Scripts/python.exe'),'-m','desktop.remote_guardian',str(os.getpid())],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,bufsize=1,creationflags=subprocess.CREATE_NO_WINDOW);process=self.process;stop=self.stop_event;ready=self.ready
  def read():
   try:
    for line in process.stdout:
     if line.strip()=='R':ready.set()
     elif line.startswith('A ') and line.strip()[2:]==str(channel['expected']):channel['ack'].set()
   except (OSError,ValueError):pass
  def heartbeat():
   while not stop.wait(.1):
    try:
     with self.write_lock:process.stdin.write('P\n');process.stdin.flush()
    except (OSError,ValueError):break
   # Cancellation wakes the pipe thread; send only the existing UP-and-exit Q.
   try:
    with self.write_lock:process.stdin.write('Q\n');process.stdin.flush()
   except (OSError,ValueError):pass
  threading.Thread(target=read,daemon=True).start();threading.Thread(target=heartbeat,daemon=True).start()
 def wait_ready(self,timeout=.8):
  if not self.ready.wait(timeout) or self.process.poll() is not None:raise ActionError('E_EXEC')
 def request_stop(self):self.stop_event.set()
 def failed(self):
  process=self.process;return bool(process and (process.poll() is not None or not self.ready.is_set() and time.monotonic()-self.started>1.5))
 def arm(self,mask,wait=True):
  self.wait_ready();self.expected=mask;self.channel['expected']=mask;self.ack.clear()
  try:
   with self.write_lock:self.process.stdin.write('H '+str(mask)+'\n');self.process.stdin.flush()
   if wait and not self.ack.wait(.2):raise ActionError('E_EXEC')
  except (OSError,ValueError):raise ActionError('E_EXEC') from None
 def stop(self):
  self.stop_event.set();process=self.process
  if process:
   try:
    with self.write_lock:process.stdin.write('Q\n');process.stdin.flush();process.stdin.close()
   except (OSError,ValueError):pass
   try:process.wait(timeout=.4)
   except subprocess.TimeoutExpired:pass
  self.process=None
