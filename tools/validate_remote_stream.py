"""Actual AP/USB stream acceptance; scripted local grants and fixture ACKs, no OS input."""
import argparse,base64,hashlib,json,secrets,select,socket,statistics,struct,subprocess,sys,threading,time
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from validate_core import connect
from wlan_phase04 import device_network
from desktop.remote_wire import decode_tick

class Stream:
 def __init__(self,token,origin='http://192.168.4.1:7342',nonce=None,path='/stream'):
  self.io=socket.create_connection(('192.168.4.1',7342),timeout=3);self.io.settimeout(3);self.io.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1);self.buffer=b'';self.nonce=nonce or base64.b64encode(secrets.token_bytes(16)).decode()
  header=f'GET {path} HTTP/1.1\r\nHost: 192.168.4.1:7342\r\nOrigin: {origin}\r\nConnection: Upgrade\r\nUpgrade: websocket\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: {self.nonce}\r\nSec-WebSocket-Protocol: esp-os-remote-v1, auth.{token}\r\n\r\n';self.io.sendall(header.encode())
  while b'\r\n\r\n' not in self.buffer:
   self.buffer+=self.more();assert len(self.buffer)<4096
  self.header,self.buffer=self.buffer.split(b'\r\n\r\n',1)
 def more(self):
  block=self.io.recv(4096)
  if not block:raise ConnectionError('Stream closed before expected frame')
  return block
 def close(self):self.io.close()
 def send(self,payload,opcode=1,masked=True,fin=True,rsv=False,split=False):
  if isinstance(payload,str):payload=payload.encode()
  n=len(payload);key=secrets.token_bytes(4);first=(128 if fin else 0)|(64 if rsv else 0)|opcode
  header=bytes([first,(128 if masked else 0)|(n if n<126 else 126)])+(struct.pack('!H',n) if n>=126 else b'')
  data=header+(key+bytes(b^key[i%4] for i,b in enumerate(payload)) if masked else payload)
  if split:
   for part in [data[:3],data[3:6],data[6:]]:self.io.sendall(part);time.sleep(.02)
  else:self.io.sendall(data)
 def receive(self):
  while len(self.buffer)<2:self.buffer+=self.more()
  opcode=self.buffer[0]&15;assert self.buffer[0]&128 and not self.buffer[1]&128;n=self.buffer[1]&127;prefix=2
  if n==126:
   while len(self.buffer)<4:self.buffer+=self.more()
   n=struct.unpack('!H',self.buffer[2:4])[0];prefix=4
  assert n!=127 and n<=2044
  while len(self.buffer)<prefix+n:self.buffer+=self.more()
  body=self.buffer[prefix:prefix+n];self.buffer=self.buffer[prefix+n:];return opcode,body
 def reply(self):
  opcode,body=self.receive();assert opcode==1;return json.loads(body)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--label',required=True);p.add_argument('--seconds',type=int,default=330);a=p.parse_args();assert a.label.isascii() and a.label.isalnum() and len(a.label)<=16 and 1<=a.seconds<=330
 d=ROOT/'data/phase07'/a.label;d.mkdir(exist_ok=True);target=d/'results.json';assert not target.exists();record={'role':__doc__,'build':json.loads((ROOT/'builds/core/sha256.json').read_text()),'tests':[],'fixture_acked':0,'fixture_errors':[],'progress':[]};key=secrets.token_hex(16);lock=threading.RLock();live=threading.Event();stop=threading.Event();generation=0;ticker=None;peer=None;process=None
 def save():target.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
 def check(name,ok,detail=None):record['tests'].append({'name':name,'status':'passed' if ok else 'failed','detail':detail});save();assert ok,name
 with (d/'serial.jsonl').open('w',encoding='utf-8') as evidence:
  c=connect(evidence)
  def rpc(command,timeout=.7):
   with lock:
    result=c.request(command,timeout=timeout)
    if not result['ok']:raise RuntimeError(command.split()[0]+':'+result['code'])
    return result['data']
  def service():
   ack='-';previous=-1
   while not stop.wait(.03):
    if not live.is_set():continue
    try:
     with lock:
      if not live.is_set():continue
      if previous!=generation:previous=generation;ack='-'
      value=decode_tick(rpc('RP_TICK '+key+' '+ack))
      if ack!='-':record['fixture_acked']+=1
      action=value['action'];ack=str(action['id'])+',OK' if action else '-'
    except Exception as ex:record['fixture_errors'].append(type(ex).__name__);stop.set();return
  web=requests.Session();web.trust_env=False
  def pair(ttl=60):
   nonlocal generation
   live.clear()
   with lock:enabled=rpc('RP_ENABLE '+key+' 35,900');generation+=1
   live.set();nonce=secrets.token_hex(16)
   def post(path,body):return web.post('http://192.168.4.1:7342'+path,data=body,headers={'Origin':'http://192.168.4.1:7342','Content-Type':'text/plain'},timeout=5).json()
   pending=post('/pair',enabled['pairing_code']+' '+nonce);check('fresh_pending_fixture',pending.get('ok') and bool(pending.get('pending')));rpc('RP_ALLOW '+key+' '+str(pending['pending'])+',35,'+str(ttl));claim=post('/claim',nonce);check('fresh_local_fixture_grant',claim.get('ok') and len(claim.get('token',''))==32);return claim['token']
  try:
   record['initial']=rpc('STATUS');check('healthy_boot',record['initial']['heap_integrity'] and record['initial']['watchdog'] and not record['initial']['safe_mode']);check('negotiated_stream','remote_stream' in c.handshake['capabilities'])
   for app in ['remote-pc','wifi']:c.request('STOP '+app)
   rpc('START wifi');rpc('START remote-pc');record['idle']=rpc('STATUS');credentials=rpc('NETKEY');ticker=threading.Thread(target=service,daemon=True);ticker.start()
   with device_network(credentials,record):
    token=pair()
    for name,kwargs in [('foreign_origin',{'origin':'http://evil.invalid'}),('bad_key',{'nonce':'x'*24}),('credential_URL',{'path':'/stream?token=not-a-real-token'})]:
     peer=Stream(token,**kwargs);check(name+'_rejected',not peer.header.startswith(b'HTTP/1.1 101'));peer.close();peer=None
    peer=Stream('0'*32);check('wrong_token_rejected',peer.header.startswith(b'HTTP/1.1 403'));peer.close();peer=Stream(token,nonce='dGhlIHNhbXBsZSBub25jZQ==');check('standard_upgrade_accept',b'Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=' in peer.header);check('credential_not_reflected',b'auth.' not in peer.header and b'Sec-WebSocket-Protocol: esp-os-remote-v1' in peer.header)
    peer.send('1 /beat',split=True)
    answer=peer.reply();check('split_masked_heartbeat',answer['n']==1 and answer['data']['ok'])
    peer.send(b'probe',opcode=9);op,body=peer.receive();check('masked_ping_pong',op==10 and body==b'probe');peer.send('2 /action move:128,-128');answer=peer.reply();check('real_stream_action_accepted',answer['n']==2 and answer['data']['ok']);time.sleep(.2);check('stream_action_fixture_ACK',rpc('RP_STATUS')['acked']>=1)
    invalid='3 /action '+('x'*116);assert len(invalid)==126;peer.send(invalid);answer=peer.reply();check('extended_length_application_rejection',answer['n']==3 and answer['data']['code']=='E_ACTION');peer.send('3 /beat');check('sequence_replay_rejected',peer.reply()['data']['code']=='E_REPLAY');peer.send('4 /beat');check('next_sequence_after_rejection',peer.reply()['data']['ok']);peer.close();peer=None;time.sleep(.2);state=rpc('RP_STATUS');check('socket_loss_revokes',not state['enabled'] and state['reason']=='controller_disconnected')
    for name,kwargs,payload in [('unmasked',{'masked':False},'1 /beat'),('fragmented',{'fin':False},'1 /beat'),('reserved_bit',{'rsv':True},'1 /beat'),('binary',{'opcode':2},b'data'),('oversize',{},b'x'*161),('control_oversize',{'opcode':9},b'x'*126),('invalid_UTF8',{},b'\xff')]:
     token=pair();peer=Stream(token);check(name+'_upgrade',peer.header.startswith(b'HTTP/1.1 101'));peer.send(payload,**kwargs);opcode,body=peer.receive();check(name+'_closes',opcode==8);peer.close();peer=None;time.sleep(.1);check(name+'_revokes',not rpc('RP_STATUS')['enabled'])
    token=pair(ttl=max(60,a.seconds+30));process=subprocess.Popen([r'C:\Program Files\nodejs\node.exe',str(ROOT/'tools/validate_remote_stream.cjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);process.stdin.write(json.dumps({'token':token,'seconds':a.seconds}));process.stdin.close()
    for line in process.stdout:
     event=json.loads(line)
     if 'progress_s' in event:record['progress'].append(event);save();print('Actual stream seconds',round(event['progress_s']),'requests',sum(event['requests'].values()),flush=True)
     else:record['controller']=event
    process.wait(timeout=10);record['driver_stderr_bytes']=len(process.stderr.read());result=record.get('controller',{});check('sustained_actual_scheduler',process.returncode==0 and result.get('seconds',0)>=a.seconds and not result.get('error'),result.get('error'));check('sustained_approval_live',result['final_state']['enabled'] and result['final_state']['active']);check('bounded_client_resources',result['max_pending']<=2 and result['max_queue']<=4 and result['max_motion']<=1 and result['max_buffered']<=1024 and result['pending_after_close']==0);check('sustained_movement_and_heartbeat',result['requests'].get('/action',0)>5 and result['requests'].get('/beat',0)>5);record['stream_rtt_median_ms']=statistics.median(result['rtt_ms']);record['stream_rtt_max_ms']=max(result['rtt_ms']);time.sleep(.2);check('normal_close_revokes',not rpc('RP_STATUS')['enabled'])
    # Verify a fixed grant expires independently of ongoing heartbeats.
    token=pair(ttl=30);peer=Stream(token);start=time.monotonic();sequence=0;close_code=None
    while time.monotonic()-start<33:
     if peer.buffer or select.select([peer.io],[],[],0)[0]:opcode,body=peer.receive()
     else:sequence+=1;peer.send(str(sequence)+' /beat');opcode,body=peer.receive()
     if opcode==8:close_code=struct.unpack('!H',body[:2])[0];break
     value=json.loads(body)
     if not value['data']['ok']:break
     time.sleep(.4)
    peer.close();peer=None;state=rpc('RP_STATUS');record['grant_test_seconds']=time.monotonic()-start;check('grant_expires_with_live_heartbeats',not state['enabled'] and state['reason']=='grant_expired');record['HTTP']=rpc('RP_HTTP');record['hardware']=rpc('STATUS');check('socket_bound_preserved',record['HTTP']['max_sockets']<=4);check('no_stream_send_failures',record['HTTP']['stream']['send_failed']==0);check('heap_stack_watchdog',record['hardware']['heap_integrity'] and record['hardware']['watchdog'] and not record['hardware']['safe_mode'] and record['hardware']['loop_stack_highwater']>=1024);check('fixture_no_errors',not record['fixture_errors'])
   live.clear();stop.set();ticker.join(1.5);rpc('STOP remote-pc');rpc('STOP wifi');record['final']=rpc('STATUS');check('cleanup_healthy',record['final']['heap_integrity'] and record['final']['watchdog']);save()
  except Exception as ex:
   record['error']=repr(ex)
   try:record['failure_remote']=rpc('RP_STATUS');record['failure_HTTP']=rpc('RP_HTTP');record['failure_hardware']=rpc('STATUS')
   except Exception:pass
   save();raise
  finally:
   if peer:peer.close()
   if process and process.poll() is None:process.kill();process.wait(timeout=5)
   live.clear();stop.set()
   if ticker:ticker.join(1.5)
   c.evidence=None
   for app in ['remote-pc','wifi']:c.request('STOP '+app)
   c.close();save()
 print('PASS',len(record['tests']),'stream median',record['stream_rtt_median_ms'],'maximum',record['stream_rtt_max_ms'])
if __name__=='__main__':main()
