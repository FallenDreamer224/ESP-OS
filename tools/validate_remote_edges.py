"""Additional actual AP HTTP parser/rate checks. No Windows input is performed."""
from pathlib import Path
import argparse,json,secrets,socket,sys,time,requests,re,threading
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from desktop.remote_wire import decode_tick
from validate_core import connect
from wlan_phase04 import device_network

def main():
 p=argparse.ArgumentParser();p.add_argument('--label',required=True);a=p.parse_args()
 if not a.label.isascii() or not a.label.replace('-','').isalnum() or len(a.label)>16:raise ValueError('Fresh short label required')
 d=ROOT/'data/phase07'/a.label;d.mkdir(exist_ok=True);target=d/'results.json';assert not target.exists();record={'build':json.loads((ROOT/'builds/core/sha256.json').read_text()),'tests':[],'role':'Actual embedded HTTP security/rate/parser fixtures; no Windows input','asset_bytes':{},'raw_fixture_timeout_seconds':5}
 def save():target.write_text(json.dumps(record,indent=2),encoding='utf-8')
 def check(name,ok,detail=None):record['tests'].append({'name':name,'status':'passed' if ok else 'failed','detail':detail});save();assert ok,name
 def exchange(data):
  record['last_exchange']={'request':data.split(b'\r\n',1)[0].decode(),'bytes_received':0}
  with socket.create_connection(('192.168.4.1',7342),timeout=5) as s:
   s.settimeout(5);s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1);s.sendall(data);parts=[]
   while True:
    try:block=s.recv(4096)
    except TimeoutError:
     record['timeout_HTTP']=c.request('RP_HTTP')['data'];record['timeout_remote']=c.request('RP_STATUS')['data'];raise
    record['last_exchange']['bytes_received']+=len(block)
    if not block:break
    parts.append(block)
    response=b''.join(parts)
    if b'\r\n\r\n' in response:
     header,body=response.split(b'\r\n\r\n',1);length=re.search(br'Content-Length: (\d+)',header,re.I)
     if length and len(body)>=int(length.group(1)):return header+b'\r\n\r\n'+body[:int(length.group(1))]
   return b''.join(parts)
 def req(path,body='',token=None,origin='http://192.168.4.1:7342'):
  text=f'POST {path} HTTP/1.1\r\nHost: 192.168.4.1:7342\r\nOrigin: {origin}\r\nContent-Length: {len(body)}\r\nConnection: close\r\n'+('Authorization: Bearer '+token+'\r\n' if token else '')+'\r\n'+body
  raw=exchange(text.encode('ascii'));return json.loads(raw.split(b'\r\n\r\n',1)[1])
 with (d/'serial.jsonl').open('w',encoding='utf-8') as e:
  c=connect(e);key=secrets.token_hex(16)
  def rpc(command,expected='OK'):
   v=c.request(command);check(command.split()[0]+'_'+expected,v['code']==expected);return v['data']
  try:
   rpc('START wifi');rpc('START remote-pc');credentials=rpc('NETKEY')
   with device_network(credentials,record):
    import hashlib
    for path in ['/','/app.js','/style.css']:
     response=exchange(f'GET {path} HTTP/1.1\r\nHost: 192.168.4.1:7342\r\nConnection: close\r\n\r\n'.encode());header,body=response.split(b'\r\n\r\n',1);check('raw_asset_'+path,b'200 OK' in header);record['asset_bytes'][path]={'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest()}
    cases=[('foreign_host',b'GET / HTTP/1.1\r\nHost: attacker.invalid\r\n\r\n',403),('missing_origin',b'POST /pair HTTP/1.1\r\nHost: 192.168.4.1:7342\r\nContent-Length: 0\r\n\r\n',403),('null_origin',b'POST /pair HTTP/1.1\r\nHost: 192.168.4.1:7342\r\nOrigin: null\r\nContent-Length: 0\r\n\r\n',403),('duplicate_length',b'POST /pair HTTP/1.1\r\nHost: 192.168.4.1:7342\r\nContent-Length: 0\r\nContent-Length: 0\r\n\r\n',413),('chunked_forbidden',b'POST /pair HTTP/1.1\r\nHost: 192.168.4.1:7342\r\nTransfer-Encoding: chunked\r\n\r\n',413),('large_body',b'POST /pair HTTP/1.1\r\nHost: 192.168.4.1:7342\r\nContent-Length: 161\r\n\r\n',413),('negative_length',b'POST /pair HTTP/1.1\r\nHost: 192.168.4.1:7342\r\nContent-Length: -1\r\n\r\n',413),('credential_URL_forbidden',b'GET /?token=not-a-real-token HTTP/1.1\r\nHost: 192.168.4.1:7342\r\n\r\n',400),('preflight_not_allowed',b'OPTIONS /action HTTP/1.1\r\nHost: 192.168.4.1:7342\r\nOrigin: http://evil.invalid\r\n\r\n',403)]
    for name,raw,code in cases:check(name,exchange(raw).startswith(('HTTP/1.1 '+str(code)).encode()))
    enabled=rpc('RP_ENABLE '+key+' 1,300');nonce=secrets.token_hex(16);pending=req('/pair',enabled['pairing_code']+' '+nonce);rpc('RP_POLL '+key);rpc('RP_ALLOW '+key+f" {pending['pending']},1,300");claim=req('/claim',nonce);token=claim['token'];seq=0
    def browser(path,payload=''):
     nonlocal seq
     seq+=1;return req(path,str(seq)+(' '+payload if payload else ''),token)
    def tick(ack='-'):return decode_tick(rpc('RP_TICK '+key+' '+ack))
    check('compact_tick_negotiated','remote_tick' in c.handshake['capabilities'])
    tick();beat=browser('/beat');check('lightweight_heartbeat',beat.get('ok') and 0<beat['grant_remaining_ms']<=300000 and len(json.dumps(beat))<64)
    check('heartbeat_payload_rejected',browser('/beat','extra')['code']=='E_INPUT')
    check('move_129_rejected',browser('/action','move:129,0')['code']=='E_ACTION');tick()
    one=browser('/action','move:128,-128');check('move_128_accepted',one['ok']);first=tick();check('compact_action_identity',first['action']['id']==one['id'] and first['action']['payload']=='move:128,-128')
    two=browser('/action','click:left');second=tick(str(one['id'])+',OK');check('ACK_and_next_action_same_tick',second['last_ack']==one['id'] and second['action']['id']==two['id'] and second['action']['payload']=='click:left')
    end=tick(str(two['id'])+',OK');check('final_compact_ACK',end['last_ack']==two['id'] and end['action'] is None)
    check('compact_action_delivered_once',tick()['action'] is None);rpc('RP_TICK '+key+' '+str(two['id'])+',OK','E_STATE')
    check('no_duplicate_ACK_count',rpc('RP_STATUS')['acked']==2)
    compact=rpc('RP_TICK '+key+' -');full=rpc('RP_POLL '+key);record['compact_state_bytes']=len(json.dumps(compact,separators=(',',':')));record['full_state_bytes']=len(json.dumps(full,separators=(',',':')));check('compact_state_reduces_USB_payload',record['compact_state_bytes']<record['full_state_bytes']//2)
    rpc('RP_REVOKE '+key);enabled=rpc('RP_ENABLE '+key+' 1,300');nonce=secrets.token_hex(16);pending=req('/pair',enabled['pairing_code']+' '+nonce);rpc('RP_POLL '+key);rpc('RP_ALLOW '+key+f" {pending['pending']},1,300");claim=req('/claim',nonce);token=claim['token'];rpc('RP_POLL '+key);began=time.monotonic();codes=[]
    # Pipeline a bounded burst on one real socket so connection handshakes
    # do not accidentally throttle the rate-limit test below its threshold.
    requests_bytes=[]
    for i in range(1,34):
     body=f'{i} move:0,0'
     requests_bytes.append((f'POST /action HTTP/1.1\r\nHost: 192.168.4.1:7342\r\nOrigin: http://192.168.4.1:7342\r\nAuthorization: Bearer {token}\r\nContent-Length: {len(body)}\r\nConnection: keep-alive\r\n\r\n'+body).encode())
    stop_tick=threading.Event();tick_errors=[];record['rate_codes']=codes
    def service_tick():
     ack='-'
     while not stop_tick.wait(.03):
      try:
       response=c.request('RP_TICK '+key+' '+ack,timeout=.7)
       if not response['ok']:raise RuntimeError(response['code'])
       state=decode_tick(response['data']);action=state['action'];ack=str(action['id'])+',OK' if action else '-'
      except Exception as ex:tick_errors.append(type(ex).__name__);return
    ticker=threading.Thread(target=service_tick,daemon=True);ticker.start()
    try:
     with socket.create_connection(('192.168.4.1',7342),timeout=3) as burst:
      burst.settimeout(3);burst.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1);burst.sendall(b''.join(requests_bytes));buffer=b''
      def more():
       block=burst.recv(4096)
       if not block:raise ConnectionError('HTTP peer closed before complete response')
       return block
      for _ in range(33):
       while b'\r\n\r\n' not in buffer:buffer+=more()
       header,buffer=buffer.split(b'\r\n\r\n',1);length=int(re.search(br'Content-Length: (\d+)',header,re.I).group(1))
       while len(buffer)<length:buffer+=more()
       reply=json.loads(buffer[:length]);buffer=buffer[length:];codes.append(reply.get('code','OK'))
    finally:stop_tick.set();ticker.join(1.5)
    record['rate_fixture_errors']=tick_errors;check('independent_rate_fixture_no_errors',not tick_errors)
    record['rate_test_seconds']=time.monotonic()-began;record['rate_codes']=codes;check('actual_rate_limit', 'E_RATE' in codes,codes);state=rpc('RP_POLL '+key);action=state.get('action')
    if action:rpc('RP_ACK '+key+f" {action['id']},OK")
    rpc('RP_REVOKE '+key);check('revocation_discards_actions',rpc('RP_POLL '+key)['queued']==0)
    before=rpc('RP_STATUS');rpc('RESTART');time.sleep(2);c.close();c=connect(e);check('device_restart_leaves_all_radios_off',not rpc('STATUS')['wifi']);rpc('START remote-pc');check('device_restart_no_old_authorization',not rpc('RP_STATUS')['enabled']);rpc('STOP remote-pc')
   record['final']=rpc('STATUS');check('final_heap_and_watchdog',record['final']['heap_integrity'] and record['final']['watchdog']);save()
  except Exception as ex:
   record['error']=repr(ex)
   try:record['failure_HTTP']=c.request('RP_HTTP')['data'];record['failure_remote']=c.request('RP_STATUS')['data']
   except Exception:pass
   save();raise
  finally:
   c.evidence=None
   for app in ['remote-pc','wifi']:c.request('STOP '+app)
   c.close();save()
 print('PASS',len(record['tests']))
if __name__=='__main__':main()
