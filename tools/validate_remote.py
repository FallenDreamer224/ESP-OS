"""Physical Remote PC protocol/HTTP acceptance; deterministic fixture acknowledgments, no Windows input."""
from pathlib import Path
import argparse,sys,json,time,secrets,statistics,requests,socket,re,threading,subprocess
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from validate_core import connect
from wlan_phase04 import device_network
from desktop.remote_wire import decode_tick
from desktop.protocol import Client,TcpTransport
from desktop.studio import Studio,BioConfig,PixelConfig
from desktop.neural_client import NeuralClient
from desktop.neural_model import Model
from desktop.filevault import FileVault,digest_file
from desktop.comfy_bridge import Comfy

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--label',required=True);args=p.parse_args()
 if not args.label.isascii() or not args.label.replace('-','').isalnum() or len(args.label)>16:raise ValueError('Fresh short label required')
 d=ROOT/'data/phase07'/args.label;d.mkdir(exist_ok=True);target=d/'results.json';assert not target.exists();record={'tests':[],'build':json.loads((ROOT/'builds/core/sha256.json').read_text(encoding='utf-8')),'role':'Physical USB/AP HTTP; repeated action execution ACKs are deterministic fixtures, not Windows input','pairing_ms':[],'http_ms':[],'delivery_ms':[],'end_to_end_ms':[]};token='';key=secrets.token_hex(16);sequence=0;last_refresh=0;tcp=None
 def save():target.write_text(json.dumps(record,indent=2),encoding='utf-8')
 def check(name,ok,detail=None):record['tests'].append({'name':name,'status':'passed' if ok else 'failed','detail':detail});save();assert ok,name
 web=requests.Session();web.trust_env=False
 with (d/'serial.jsonl').open('w',encoding='utf-8') as e:
  c=connect(e);wire_request=c.request;wire_lock=threading.RLock();http_wait=threading.Event();heartbeat_stop=threading.Event();action_mode=threading.Event();delivered_actions={};acked_actions={};record['compact_tick_polls']=0;record['fixture_heartbeat_polls']=0;record['fixture_heartbeat_errors']=[]
  def raw_request(command,timeout=None):
   with wire_lock:return wire_request(command,timeout)
  c.request=raw_request
  def heartbeat():
   pending_ack=None;last_empty=0
   while not heartbeat_stop.wait(.03):
    if action_mode.is_set():
     try:
      with wire_lock:
       if not action_mode.is_set():continue
       response=wire_request('RP_TICK '+key+' '+(str(pending_ack)+',OK' if pending_ack else '-'),timeout=.7)
       if not response['ok']:raise RuntimeError(response['code'])
       value=decode_tick(response['data']);record['compact_tick_polls']+=1
       if pending_ack:acked_actions[pending_ack]=time.monotonic();pending_ack=None
       if value['action']:
        action=value['action'];delivered_actions[action['id']]={**action,'received':time.monotonic()};pending_ack=action['id']
     except Exception as error:
      record['fixture_heartbeat_errors'].append(type(error).__name__);action_mode.clear()
     continue
    if not http_wait.is_set() or time.monotonic()-last_empty<.2:continue
    try:
     with wire_lock:
      if not http_wait.is_set():continue
      response=wire_request('RP_TICK '+key+' -',timeout=.7);last_empty=time.monotonic();record['fixture_heartbeat_polls']+=1
     if response.get('ok') and response.get('data',{}).get('v'):record['fixture_heartbeat_errors'].append('Unexpected action during declared empty-queue phase')
    except Exception as error:
     if len(record['fixture_heartbeat_errors'])<20:record['fixture_heartbeat_errors'].append(type(error).__name__)
  heartbeat_thread=threading.Thread(target=heartbeat,daemon=True);heartbeat_thread.start()
  def rpc(cmd,expected='OK'):
   value=raw_request(cmd);check(cmd.split()[0]+'_'+expected,value['code']==expected);return value['data']
  def post(path,body='',auth=None,origin='http://192.168.4.1:7342',maintain_host=None):
   # Only declared empty-queue phases use this heartbeat. It cannot consume
   # valid queued actions in action/aggregation/cancellation/queue tests.
   if maintain_host is None:maintain_host=path in ['/pair','/claim','/status','/beat'] or auth is not None and auth!=token
   if maintain_host:http_wait.set()
   try:
    start=time.monotonic();response=web.post('http://192.168.4.1:7342'+path,data=body,headers={'Origin':origin,'Content-Type':'text/plain',**({'Authorization':'Bearer '+auth} if auth else {})},timeout=3);record['http_ms'].append((time.monotonic()-start)*1000);return response
   finally:
    if maintain_host:
     http_wait.clear()
     with wire_lock:pass
  def browser(path,payload='',maintain_host=None):
   nonlocal sequence
   sequence+=1;return post(path,str(sequence)+(' '+payload if payload else ''),token,maintain_host=maintain_host).json()
  def burst(payloads):
   nonlocal sequence
   chunks=[]
   for index,payload in enumerate(payloads):
    sequence+=1;body=str(sequence)+' '+payload;connection='close' if index+1==len(payloads) else 'keep-alive'
    chunks.append((f'POST /action HTTP/1.1\r\nHost: 192.168.4.1:7342\r\nOrigin: http://192.168.4.1:7342\r\nAuthorization: Bearer {token}\r\nContent-Length: {len(body)}\r\nConnection: {connection}\r\n\r\n'+body).encode())
   replies=[];buffer=b''
   with socket.create_connection(('192.168.4.1',7342),timeout=3) as peer:
    peer.settimeout(3);peer.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1);peer.sendall(b''.join(chunks))
    def more():
     block=peer.recv(4096)
     if not block:raise ConnectionError('HTTP peer closed before complete burst response')
     return block
    for _ in payloads:
     while b'\r\n\r\n' not in buffer:buffer+=more()
     header,buffer=buffer.split(b'\r\n\r\n',1);length=int(re.search(br'Content-Length: (\d+)',header,re.I).group(1))
     while len(buffer)<length:buffer+=more()
     replies.append(json.loads(buffer[:length]));buffer=buffer[length:]
   return replies
  def pulse():
   nonlocal last_refresh
   value=rpc('RP_POLL '+key)
   if token:browser('/status')
   record['last_remote']={k:v for k,v in value.items() if k!='action'};last_refresh=time.monotonic();return value
  def pair(mask=63,ttl=300):
   nonlocal token,sequence,last_refresh
   token='';sequence=0;start=time.monotonic();enabled=rpc('RP_ENABLE '+key+f' {mask},300');nonce=secrets.token_hex(16);pending=post('/pair',enabled['pairing_code']+' '+nonce).json();check('pair_pending_requires_local_approval',pending.get('ok') and bool(pending.get('pending')));check('pending_cannot_claim',post('/claim',nonce).json().get('waiting'));check('pending_request_visible_over_USB',rpc('RP_POLL '+key)['pending']==pending['pending']);rpc('RP_ALLOW '+key+f" {pending['pending']},{mask},{ttl}");claimed=post('/claim',nonce).json();check('approved_controller_claim',claimed.get('ok') and len(claimed.get('token',''))==32);token=claimed['token'];record['pairing_ms'].append((time.monotonic()-start)*1000);rpc('RP_POLL '+key);last_refresh=time.monotonic();return nonce
  def aware(cmd,timeout=None):
   if time.monotonic()-last_refresh>.3:pulse()
   return raw_request(cmd,timeout)
  try:
   for app in ['remote-pc','biosim','pixelforge','neural-lab','image-ai','filevault','wifi']:raw_request('STOP '+app)
   record['initial']=rpc('STATUS');check('production07',record['initial']['firmware']=='0.7.0');rpc('START remote-pc');record['idle_remote']=rpc('RP_STATUS');check('default_disabled',not record['idle_remote']['enabled']);rpc('STOP remote-pc');rpc('START wifi');record['wifi_only']=rpc('STATUS');rpc('START remote-pc');record['wifi_remote']=rpc('STATUS');credentials=rpc('NETKEY')
   with device_network(credentials,record,lambda:tcp.close() if tcp else None):
    for path,word in [('/','ESP OS Remote PC'),('/app.js','getRandomValues'),('/style.css','touch-action')]:
     response=web.get('http://192.168.4.1:7342'+path,timeout=3);check('physical_static_asset_'+path,response.status_code==200 and word in response.text);check('CSP_and_no_store_'+path,'frame-ancestors' in response.headers.get('Content-Security-Policy','') and response.headers.get('Cache-Control')=='no-store')
    check('disabled_before_local_enable',post('/action','1 click:left').json()['code']=='E_DISABLED');check('foreign_origin_denied',post('/pair','000000 '+'a'*32,origin='http://evil.invalid').status_code==403)
    tcp=Client(TcpTransport(),e);auth=tcp.request('AUTH '+credentials['token']);check('existing_TCP_auth_unchanged',auth['ok']);tcp.hello();check('TCP_cannot_access_host_agent',tcp.request('RP_STATUS')['code']=='E_USB_ONLY');tcp.close();tcp=None
    nonce=pair();check('claim_single_use',post('/claim',nonce).json()['code']=='E_REPLAY');pulse();rpc('RP_POLL '+'0'*32,'E_OWNER');rpc('RP_POLL '+key);check('wrong_browser_token',post('/action','1 click:left','0'*32).json()['code']=='E_AUTH');pulse();check('unsupported_action_denied',browser('/action','shell:whoami',True)['code']=='E_ACTION');pulse();check('malformed_delta_denied',browser('/action','move:999,0',True)['code']=='E_ACTION');pulse();seq=sequence;check('sequence_replay_denied',post('/status',str(seq),token).json()['code']=='E_REPLAY')
    pair()
    check('compact_tick_negotiated','remote_tick' in c.handshake['capabilities']);action_mode.set()
    for index in range(100):
     before=time.monotonic();queued=browser('/action','move:1,-1');check('fixture_enqueue_'+str(index),queued.get('ok'));deadline=time.monotonic()+2
     while queued['id'] not in acked_actions and time.monotonic()<deadline and action_mode.is_set():time.sleep(.01)
     check('fixture_compact_ACK_'+str(index),queued['id'] in acked_actions)
     delivered=delivered_actions[queued['id']];check('fixture_USB_identity_'+str(index),delivered['session']!=0 and delivered['payload']=='move:1,-1')
     record['delivery_ms'].append((delivered['received']-before)*1000);record['end_to_end_ms'].append((acked_actions[queued['id']]-before)*1000)
     if index%10==0:record.setdefault('samples',[]).append(rpc('STATUS'));print('Physical controlled fixture actions',index+1,flush=True)
     time.sleep(.04)
    action_mode.clear()
    with wire_lock:pass
    check('100_actual_embedded_ACKs',pulse()['acked']>=100);record['active_remote']=rpc('RP_STATUS')
    # Adjacent movement aggregation and explicit pending cancellation.
    first,second=burst(['move:1,1','move:2,2']);check('movement_aggregation',first['id']==second['id']);delivered=rpc('RP_POLL '+key)['action'];check('aggregated_values',delivered['payload']=='move:3,3');rpc('RP_ACK '+key+f" {delivered['id']},OK");pending=browser('/action','click:left');check('pending_cancelled',browser('/cancel',str(pending['id'])).get('ok'));check('cancel_not_delivered',rpc('RP_POLL '+key)['action'] is None)
    # A sustained modest coexistence session; telemetry/action fixtures remain explicit.
    c.request=aware;s=Studio(c);s.bio_new(BioConfig(width=32,capacity=64,initial=16),True);check('BioSim_neural_regression',s.call('BIO_STATUS')['neural']);check('PixelForge_regression',s.pixel_generate(PixelConfig(width=32))['metadata']['origin']=='ESP32');s.start('filevault');s.start('neural-lab');n=NeuralClient(c);n.call('NN_LOAD /native-05-xor.nn05');m=Model.decode((ROOT/'data/phase05/native-export.nn05').read_bytes());check('NeuralLab_exact_physical_regression',n.infer([0,1],m,100)['exact']);v=FileVault(c);fixture=d/'fixture.bin';fixture.write_bytes(bytes(range(256))*2);remote='/remote07-'+args.label+'.bin';check('fixture_destination_unused',v.exists(remote) is None);up=v.upload(fixture,remote);down=v.download(remote,d/'download.bin');check('FileVault_transfer_SHA',up['sha256']==down['sha256']==digest_file(fixture));v.call('FV_DELETE '+remote);s.start('image-ai');owner=secrets.token_hex(16);s.call('IA_BIND '+owner);j=s.call('IA_NEW '+secrets.token_hex(16)+' 256,256,8,1,42,60');s.call('IA_BACKEND ON');s.call('IA_STATE '+str(j['id'])+' submitted:00000000-0000-4000-8000-000000000001');s.call('IA_STATE '+str(j['id'])+' completed:'+'a'*64);check('ImageAI_physical_fixture_regression',s.call('IA_STATUS '+str(j['id']))['state']=='completed');record['coexistence']=s.call('STATUS');check('ComfyUI_still_discoverable',bool(Comfy().discover()['checkpoints']))
    record['post_storage_lease']=rpc('RP_STATUS');pair();check('fresh_local_approval_after_storage',pulse()['active'])
    # Execute the unchanged served scheduler through real HTTP, not a host model.
    # Its private token travels only over stdin; stdout contains safe counters.
    pair();action_mode.set()
    process=subprocess.Popen([r'C:\Program Files\nodejs\node.exe',str(ROOT/'tools/validate_remote_scheduler.cjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
     output,errors=process.communicate(json.dumps({'token':token}),timeout=70);scheduler=json.loads(output);record['physical_controller_scheduler']=scheduler;sequence=scheduler['last_sequence'];check('actual_controller_scheduler_60s',process.returncode==0 and scheduler['seconds']>=60 and not scheduler['error']);check('actual_scheduler_bounded_queue',scheduler['max_queue']<=4 and scheduler['max_pending_motion']<=1 and scheduler['outstanding']==0);check('actual_scheduler_motion_and_idle_heartbeats',scheduler['requests'].get('/action',0)>50 and scheduler['requests'].get('/beat',0)>20)
    finally:
     if process.poll() is None:process.kill();process.communicate()
     time.sleep(.15);action_mode.clear()
     with wire_lock:pass
    check('scheduler_session_remains_active',pulse()['active']);sustained_start=time.monotonic();count=0
    record['sustained_schedule']='600ms from request-start; lightweight heartbeat, independent compact USB servicing'
    while time.monotonic()-sustained_start<45:
     began=time.monotonic();rpc('RP_POLL '+key);reply=browser('/beat');check('sustained_beat_'+str(count),reply.get('ok'));count+=1;time.sleep(max(0,.6-(time.monotonic()-began)))
    record['sustained_seconds']=time.monotonic()-sustained_start;record['sustained_polls']=count;check('sustained_session_alive',pulse()['active'])
    for app in ['biosim','pixelforge','neural-lab','image-ai','filevault']:rpc('STOP '+app)
    c.request=raw_request
    # Capability, expiry and bounded queue failure paths each use fresh local approval fixtures.
    pair(32);check('mouse_permission_denied',browser('/action','click:left')['code']=='E_PERMISSION');rpc('RP_POLL '+key);check('telemetry_only_no_launcher',not browser('/status')['apps'])
    pair(1);pulse()
    queue_burst=burst(['click:left']*9)
    for reply in queue_burst[:8]:check('bounded_queue_slot',reply.get('ok'))
    check('queue_full_revokes',queue_burst[-1]['code']=='E_QUEUE_FULL');check('queue_full_discarded',not rpc('RP_POLL '+key)['enabled'])
    pair(1);queued=browser('/action','click:left');rpc('RP_POLL '+key);time.sleep(1.1);check('lost_ACK_revokes',not rpc('RP_POLL '+key)['enabled'])
    pair(1);time.sleep(1.6);check('host_heartbeat_expiry',not browser('/status').get('ok'));check('expired_host_no_resume',not rpc('RP_POLL '+key)['enabled'])
    pair(1)
    for _ in range(12):rpc('RP_POLL '+key);time.sleep(.25)
    check('controller_heartbeat_expiry',not rpc('RP_POLL '+key)['enabled'])
    pair(32,30);start=time.monotonic()
    while time.monotonic()-start<30.5:
     value=pulse()
     if not value['enabled']:break
     time.sleep(.25)
    check('fixed_session_expiration',not rpc('RP_POLL '+key)['enabled'])
    pair(1);c.hello();check('HELLO_revokes_authorization',not rpc('RP_STATUS')['enabled']);rpc('RP_POLL '+key,'E_OWNER')
    enabled=rpc('RP_ENABLE '+key+' 1,300')
    for _ in range(3):
     rpc('RP_POLL '+key);check('wrong_pairing_rejected',not post('/pair','000000 '+secrets.token_hex(16)).json()['ok'])
    check('pairing_attempt_limit',not rpc('RP_STATUS')['enabled'])
    # Application resource rejection with the prior world's CRC intact.
    rpc('STOP remote-pc');s.bio_new(BioConfig(width=128,capacity=1024,initial=128));s.pixel_generate(PixelConfig(width=32));old=s.call('BIO_STATUS')['crc'];rpc('SET floor 200000');rpc('START remote-pc','E_RESOURCE');check('resource_rejection_preserves_existing_world',s.call('BIO_STATUS')['crc']==old);rpc('SET floor 65536');rpc('STOP biosim');rpc('STOP pixelforge')
   rpc('STOP wifi');record['cleanup']=[rpc('STATUS') for _ in range(8)];check('cleanup_stable_and_integrity',all(x['heap_integrity'] for x in record['cleanup']) and max(x['heap'] for x in record['cleanup'])-min(x['heap'] for x in record['cleanup'])<1024);record['final']=rpc('STATUS');check('final_health',record['final']['watchdog'] and not record['final']['safe_mode']);check('empty_queue_heartbeat_fixture_no_errors',not record['fixture_heartbeat_errors']);record['medians']={name:statistics.median(record[name]) for name in ['pairing_ms','http_ms','delivery_ms','end_to_end_ms']};save()
  except Exception as ex:
    record['error']=repr(ex)
    try:record['failure_remote']=raw_request('RP_STATUS')['data'];record['failure_http']=raw_request('RP_HTTP')['data']
    except Exception:pass
    save();raise
  finally:
   action_mode.clear();http_wait.clear();heartbeat_stop.set();heartbeat_thread.join(1.5);c.request=raw_request;c.request('SET floor 65536');
   for app in ['remote-pc','biosim','pixelforge','neural-lab','image-ai','filevault','wifi']:c.request('STOP '+app)
   c.close();save()
 print('PASS',len(record['tests']))
if __name__=='__main__':main()
