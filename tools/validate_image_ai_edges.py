"""Exclusive physical edge suite; temporarily joins ESP AP; real owned GPU cancel/reconcile. Requires existing illustrious checkpoint and Phase05 XOR fixture."""
from pathlib import Path
import sys,json,time,uuid,statistics,threading
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r));sys.path.insert(0,str(r/'tools'))
from validate_core import connect
from desktop.studio import Studio,BioConfig,PixelConfig
from desktop.protocol import Client,TcpTransport,ProtocolError
from desktop.comfy_bridge import Comfy
from desktop.image_jobs import Coordinator
from wlan_phase04 import device_network
import argparse
p=argparse.ArgumentParser();p.add_argument('--label',required=True);a=p.parse_args()
if not a.label.isascii() or not a.label.replace('-','').isalnum() or len(a.label)>16:raise ValueError('Fresh short ASCII label required')
d=r/'data/phase06'/a.label;d.mkdir(exist_ok=True);output=d/'results.json';assert not output.exists()
result={'tests':[],'tcp_ms':[],'build':json.loads((r/'builds/core/sha256.json').read_text()),'fixture_note':'TCP/restart job events are simulated fixtures; cancel and reconciliation sections use real owned ComfyUI prompts.'}
def save():output.write_text(json.dumps(result,indent=2),encoding='utf-8')
def check(n,ok,detail=None):
 result['tests'].append({'name':n,'status':'passed' if ok else 'failed','detail':detail});save();print(n,bool(ok),flush=True);assert ok,n
with (d/'serial.jsonl').open('w',encoding='utf-8') as e:
 c=connect(e);s=Studio(c);owner=uuid.uuid4().hex;tcp=None
 def req(cmd,expected='OK',client=None):
  q=(client or c).request(cmd);check(cmd.split()[0]+'_'+expected,q['code']==expected);return q['data']
 try:
  for app in ['image-ai','biosim','pixelforge','neural-lab','wifi']:c.request('STOP '+app)
  s.bio_new(BioConfig(width=128,capacity=1024,initial=128));s.pixel_generate(PixelConfig(width=128));old=s.call('BIO_STATUS')['crc'];req('SET floor 200000');req('START image-ai','E_RESOURCE');check('rejection_preserves_world',s.call('BIO_STATUS')['crc']==old);req('SET floor 65536');req('STOP biosim');req('STOP pixelforge')
  req('START image-ai');req('IA_BIND '+owner);key=s.call('NETKEY');req('START wifi')
  with device_network(key,result,lambda:tcp.close() if tcp else None):
   tcp=Client(TcpTransport(),e);req('IA_CAPS','E_AUTH',tcp);req('AUTH '+key['token'],client=tcp);tcp.hello();req('IA_LIST','E_OWNER',tcp);req('IA_BIND '+'a'*32,'E_OWNER',tcp);req('IA_BIND '+owner,client=tcp);req('IA_BACKEND ON',client=tcp)
   ids=[]
   for index in range(4):
    start=time.monotonic();j=req('IA_NEW '+uuid.uuid4().hex+' 256,256,8,1,42,120',client=tcp)['id'];result['tcp_ms'].append((time.monotonic()-start)*1000);ids.append(j)
   req('IA_NEW '+uuid.uuid4().hex+' 256,256,8,1,42,120','E_QUEUE_FULL',tcp);req('IA_STATUS '+str(ids[0]),'E_OWNER');backend=str(uuid.uuid4());req(f'IA_STATE {ids[0]} submitted:'+backend,client=tcp)
   for j in ids[1:]:req(f'IA_CANCEL {j}',client=tcp);req(f'IA_DROP {j}',client=tcp)
   tcp.close();tcp=None;time.sleep(.5)
  req('IA_BIND '+owner);check('TCP_disconnect_interrupted',req(f'IA_STATUS {ids[0]}')['state']=='interrupted');req(f'IA_RECON {ids[0]} '+backend);req(f'IA_STATE {ids[0]} failed:fixture_finished');req(f'IA_DROP {ids[0]}');check('PC_network_restored',result.get('original_network_restored') and result.get('temporary_profile_removed'));req('STOP wifi')
  before=req('IA_LIST')['epoch'];j=req('IA_NEW '+uuid.uuid4().hex+' 256,256,8,1,42,120')['id'];req('RESTART');time.sleep(2);c.close();c=connect(e);s=Studio(c);req('START image-ai');req('IA_BIND '+owner);after=req('IA_LIST');check('restart_epoch_and_empty_queue',after['epoch']!=before and not after['jobs']);req('STOP image-ai')
  backend_client=Comfy();verified=backend_client.targeted_interrupt_supported();check('targeted_cancel_source_verified',verified)
  def device(cmd,allowed=('OK',)):
   q=c.request(cmd)
   if q['code'] not in allowed:raise ProtocolError(q['code'],cmd.split()[0])
   return q['data']
  config={'checkpoint':'illustriousXL11_v11.safetensors','positive':'a small red robot with a green plant, simple illustration','negative':'text, watermark','width':256,'height':256,'steps':100,'cfg':5.,'sampler':'euler','scheduler':'normal','batch':1,'seed':44}
  manager=Coordinator(device,backend_client,r/'userdata/image-ai'/a.label);row=manager.create(config);cancel=threading.Event()
  def progress(event):
   if event.get('progress',{}).get('done',0)>=1:cancel.set()
  # Progress is None while loading: avoid treating that as a numeric event.
  def observe(event):
   if (event.get('progress') or {}).get('done',0)>=1:cancel.set()
  cancelled=manager.execute(row,config,notify=observe,cancel=cancel.is_set,targeted_cancel=verified);result['real_cancel']=cancelled;check('real_owned_cancellation',cancelled['state']=='cancelled' and manager.state(row)['state']=='cancelled')
  config.update(steps=8,seed=45);row=manager.create(config);lost=False
  def disconnect(event):
   global lost
   if not lost and (event.get('progress') or {}).get('done',0)>=1:c.hello();lost=True
  try:manager.execute(row,config,notify=disconnect)
  except ProtocolError:pass
  check('owned_connection_loss_observed',lost and row['state']=='interrupted');original=row['backend_id'];manager=Coordinator(device,Comfy(),r/'userdata/image-ai'/a.label);restored=next(x for x in manager.journal.jobs if x['reference']==row['reference']);complete=manager.execute(restored,config,resume=True);result['reconciled_real']=complete;check('real_reconcile_without_resubmission',complete['state']=='completed' and complete['backend_id']==original and manager.state(complete)['state']=='completed')
  req('STOP image-ai');result['final']=s.call('STATUS');check('final_watchdog_and_heap',result['final']['heap_integrity'] and result['final']['watchdog'] and not result['final']['safe_mode']);result['tcp_create_median_ms']=statistics.median(result['tcp_ms']);save()
 except Exception as ex:result['error']=repr(ex);save();raise
 finally:
  if tcp:tcp.close()
  c.request('SET floor 65536');c.request('STOP wifi');c.close();save()
