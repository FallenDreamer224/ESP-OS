"""Physical Image AI queue acceptance. Backend state events here are deterministic TEST FIXTURES."""
import argparse,json,sys,time,uuid,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from validate_core import connect
from desktop.studio import Studio,BioConfig,PixelConfig
from desktop.neural_client import NeuralClient
from desktop.neural_model import Model

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
 if not args.label.isascii() or not args.label.replace('-','').isalnum() or len(args.label)>16:raise ValueError('Fresh short ASCII label required')
 folder=ROOT/'data/phase06'/args.label;folder.mkdir(parents=True,exist_ok=True);path=folder/'hardware.json'
 if path.exists():raise RuntimeError('Preserve earlier evidence; use a fresh label')
 result={'tests':[],'samples':[],'create_ms':[],'build':json.loads((ROOT/'builds/core/sha256.json').read_text()),'backend_role':'SIMULATED backend events for physical coordination tests; no diffusion generation in this suite'}
 def save():path.write_text(json.dumps(result,indent=2),encoding='utf-8')
 def check(name,ok,detail=None):
  result['tests'].append({'name':name,'status':'passed' if ok else 'failed','detail':detail});save()
  if not ok:raise AssertionError(name)
 with (folder/'serial.jsonl').open('w',encoding='utf-8') as evidence:
  c=connect(evidence);s=Studio(c);owner=uuid.uuid4().hex
  def req(command,code='OK'):
   r=c.request(command);check(command.split()[0]+'_'+code,r['code']==code,r);return r['data']
  def bind():req('IA_BIND '+owner)
  def create(ttl=120):
   before=time.monotonic();v=req('IA_NEW '+uuid.uuid4().hex+' 256,256,8,1,42,'+str(ttl));result['create_ms'].append((time.monotonic()-before)*1000);return v['id']
  try:
   result['initial']=s.call('STATUS');check('production06',result['initial']['firmware']=='0.6.0');req('IA_CAPS');req('START image-ai');bind();result['active']=req('IA_LIST');req('IA_BIND '+'f'*32,'E_OWNER')
   req('IA_NEW bad 256,256,8,1,42,120','E_INPUT');req('IA_NEW '+uuid.uuid4().hex+' 257,256,8,1,42,120','E_VALUE')
   for cycle in range(100):
    jid=create();pid=str(uuid.uuid4());req(f'IA_STATE {jid} running','E_STATE');req('IA_BACKEND ON');req(f'IA_STATE {jid} submitted:{pid}');req(f'IA_STATE {jid} submitted:{pid}','E_STATE');req(f'IA_STATE {jid} running');req(f'IA_PROGRESS {jid} 4,8');req(f'IA_PROGRESS {jid} 9,8','E_VALUE');req(f'IA_STATE {jid} completed:'+('a'*64));check('completed_fixture',req(f'IA_STATUS {jid}')['state']=='completed');req(f'IA_DROP {jid}')
    if cycle%10==0:result['samples'].append(s.call('STATUS'));print('Physical fixture cycles',cycle+1,flush=True)
   ids=[create() for _ in range(4)];req('IA_NEW '+uuid.uuid4().hex+' 256,256,8,1,42,120','E_QUEUE_FULL');check('capacity_four',len(req('IA_LIST')['jobs'])==4)
   for jid in ids:req(f'IA_CANCEL {jid}');check('queued_cancellation',req(f'IA_STATUS {jid}')['state']=='cancelled');req(f'IA_DROP {jid}')
   ref=uuid.uuid4().hex;jid=req('IA_NEW '+ref+' 256,256,8,1,42,120')['id'];req('IA_NEW '+ref+' 256,256,8,1,42,120','E_EXISTS');req('IA_BACKEND OFF');req(f'IA_STATE {jid} submitted:'+str(uuid.uuid4()),'E_STATE');req(f'IA_STATE {jid} failed:backend_unavailable');req(f'IA_DROP {jid}')
   jid=create(10);time.sleep(10.3);check('job_expiration',req(f'IA_STATUS {jid}')['state']=='interrupted');req(f'IA_DROP {jid}')
   req('IA_BACKEND ON');jid=create();pid=str(uuid.uuid4());req(f'IA_STATE {jid} submitted:{pid}');c.hello();req('IA_STATUS '+str(jid),'E_OWNER');bind();check('hello_marks_interrupted',req(f'IA_STATUS {jid}')['state']=='interrupted');req(f'IA_RECON {jid} '+str(uuid.uuid4()),'E_VALUE');req(f'IA_RECON {jid} '+pid);req(f'IA_CANCEL {jid}');check('cancel_requires_backend_ack',req(f'IA_STATUS {jid}')['state']=='submitted');req(f'IA_STATE {jid} cancelled');req(f'IA_DROP {jid}')
   for app in ['biosim','pixelforge','neural-lab']:c.request('STOP '+app)
   bio=s.bio_new(BioConfig(width=32,capacity=64,initial=16),True);check('neural_BioSim_regression',bio['stats']['neural']);check('PixelForge_regression',s.pixel_generate(PixelConfig(width=32))['metadata']['origin']=='ESP32');n=NeuralClient(c);s.start('filevault');s.start('neural-lab');n.call('NN_LOAD /native-05-xor.nn05');m=Model.decode((ROOT/'data/phase05/native-export.nn05').read_bytes());check('NeuralLab_regression',n.infer([0,1],m,100)['exact']);result['coexistence']=s.call('STATUS');check('queue_during_coexistence',req('IA_LIST')['capacity']==4)
   for app in ['biosim','pixelforge','neural-lab']:req('STOP '+app)
   req('STOP image-ai');result['cleanup']=[s.call('STATUS') for _ in range(8)];check('heap_integrity_cleanup',all(x['heap_integrity'] for x in result['cleanup']));check('stable_cleanup',max(x['heap'] for x in result['cleanup'])-min(x['heap'] for x in result['cleanup'])<1024)
   req('SET floor 200000');req('START image-ai');bind();req('STOP image-ai');req('SET floor '+str(result['initial']['floor']));result['final']=s.call('STATUS');result['creation_median_ms']=statistics.median(result['create_ms']);result['creation_worst_ms']=max(result['create_ms']);print('PASS',len(result['tests']),'checks',flush=True)
  except Exception as ex:result['error']=repr(ex);save();raise
  finally:
   c.request('SET floor '+str(result.get('initial',{}).get('floor',65536)));c.close();save()
if __name__=='__main__':main()
