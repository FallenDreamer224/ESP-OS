"""Developer-test adapter to the unchanged served browser stream class. No retries."""
import json,queue,subprocess,threading,time
from pathlib import Path
class StreamClient:
 def __init__(self,token):
  self.sequence=0;self.events=queue.Queue();self.process=subprocess.Popen([r'C:\Program Files\nodejs\node.exe',str(Path(__file__).with_name('remote_stream_bridge.cjs'))],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
  def read():
   try:
    for line in self.process.stdout:self.events.put(json.loads(line))
   except Exception:self.events.put({'error':'Bridge read failure'})
   finally:self.events.put({'error':'Bridge closed'})
  self.reader=threading.Thread(target=read,daemon=True);self.reader.start()
  self.process.stdin.write(json.dumps({'token':token})+'\n');self.process.stdin.flush()
  try:
   value=self.events.get(timeout=3)
   if not value.get('ready'):raise RuntimeError(value.get('error',value.get('reason','Stream handshake failed')))
  except Exception:self.close();raise
 def request(self,path,payload=''):
  self.sequence+=1;self.process.stdin.write(json.dumps({'id':self.sequence,'path':path,'payload':payload})+'\n');self.process.stdin.flush();deadline=time.monotonic()+2.5
  while time.monotonic()<deadline:
   value=self.events.get(timeout=max(.01,deadline-time.monotonic()))
   if value.get('error') or value.get('event')=='closed':raise RuntimeError(value.get('error',value.get('reason','Stream closed')))
   if value.get('id')==self.sequence:return value['data']
  raise TimeoutError('Stream response deadline')
 def close(self):
  try:self.process.stdin.close();self.process.wait(timeout=2)
  except (OSError,ValueError,subprocess.TimeoutExpired):
   if self.process.poll() is None:self.process.kill();self.process.wait(timeout=2)
