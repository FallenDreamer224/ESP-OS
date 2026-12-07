"""Physical placement/latency/admission/session checks for the final Neural Lab."""
import argparse,json,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tools'))
from desktop.neural_model import Model,create_model
from desktop.neural_client import NeuralClient
from desktop.studio import Studio,BioConfig,PixelConfig
from desktop.filevault import FileVault
from validate_core import connect

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--label',default='capacity-release');args=parser.parse_args()
 if not args.label.isascii() or not args.label.replace('-','').isalnum() or len(args.label)>16:raise ValueError('Short ASCII label required')
 d=ROOT/'data/phase05'/args.label;d.mkdir(exist_ok=True);path=d/'neural.json'
 if path.exists():raise RuntimeError('Preserve previous benchmark evidence')
 result={'tests':[],'placement':[],'transport_usb':[],'build':json.loads((ROOT/'builds/core/sha256.json').read_text())}
 def save():path.write_text(json.dumps(result,indent=2))
 def check(n,ok):result['tests'].append({'name':n,'status':'passed' if ok else 'failed'});save();print(n,bool(ok),flush=True);assert ok,n
 with (d/'neural.jsonl').open('w') as e:
  c=connect(e);n=NeuralClient(c);s=Studio(c);v=FileVault(c);original_floor=None
  try:
   for app in ['biosim','pixelforge','neural-lab']:c.request('STOP '+app)
   n.start('filevault');ns='/nn05-'+args.label;check('new_benchmark_namespace',not v.exists(ns));v.call('FV_MKDIR '+ns)
   result['capacity']=[]
   for arithmetic,topology in [(0,[64,128,61]),(1,[64,84,116,40]),(2,[64,84,116,40])]:
    capacity_model=create_model(topology,['relu']*(len(topology)-2)+['linear'],'capacity'+str(arithmetic),17)
    if arithmetic:capacity_model=capacity_model.quantized(arithmetic,np.random.default_rng(7).uniform(-1,1,(8,64)))
    model_file=d/('capacity-'+str(arithmetic)+'.nn05');model_file.write_bytes(capacity_model.encode());deployment=n.deploy(model_file,ns+'/model.nn05',v.exists(ns+'/model.nn05'));actual=n.infer(np.ones(64)*.125,capacity_model,200)
    result['capacity'].append({'configuration':capacity_model.configuration(),'deployment':deployment,'inference':actual});check('maximum_model_tensor_agreement',actual['exact'] if arithmetic else actual['raw_max_difference']<2e-5);save()
   m=create_model([64,128,80,16],['relu','relu','linear'],'placement',1).quantized(1,np.random.default_rng(4).uniform(-1,1,(8,64)));local=d/'placement.nn05';local.write_bytes(m.encode())
   for core in [0,1]:
    c.request('STOP neural-lab');n.call('NN_CORE '+str(core));n.deploy(local,ns+'/model.nn05',v.exists(ns+'/model.nn05'));s.bio_new(BioConfig(width=64,capacity=256,initial=128,seed=88,environment=4,regeneration=32,hazards=0));s.call('BIO_RUN 100');before=s.call('BIO_STATUS');start=time.monotonic();answer=n.infer(np.ones(64)*.25,m,1000);after=s.call('BIO_STATUS');seconds=time.monotonic()-start;result['placement'].append({'nn_core':core,'bio_core':after['core'],'seconds':seconds,'bio_observed_tps':(after['tick']-before['tick'])/seconds,'inference':answer,'system':n.call('STATUS')});check('placement_exact_tensors',answer['exact'] and answer['status']['core']==core);s.call('BIO_PAUSE')
   s.call('STOP biosim');s.call('STOP neural-lab');n.call('NN_CORE 0');small=ROOT/'examples/neural/xor-1.nn05';m=Model.decode(small.read_bytes());n.deploy(small,ns+'/model.nn05',True)
   for x in [[0,0],[0,1],[1,0],[1,1]]:
    answer=n.infer(x,m,100);result['transport_usb'].append(answer);check('USB_neural_tensor_agreement',answer['exact'])
   # Start AP with an active neural worker, then preserve credentials by stopping it without rotation.
   for off in range(0,2,6):n.call('NN_INPUT 0 0,1')
   job=n.call('NN_RUN 10000')['job'];boot=n.call('STATUS')['boots'];n.call('START wifi');check('wifi_activation_during_inference',n.call('STATUS')['wifi']);n.call('NN_CANCEL '+str(job));n.call('STOP wifi');check('radio_activation_no_restart',n.call('STATUS')['boots']==boot)
   # HELLO changes ownership and cancels an incomplete input/job without unloading weights.
   n.call('NN_INPUT 0 0,1');job=n.call('NN_RUN 10000')['job'];prior=n.call('NN_STATUS')['crc'];c.close();c=connect(e);n=NeuralClient(c);v=FileVault(c);st=n.call('NN_STATUS');check('reconnect_cancels_owned_job_keeps_model',not st['busy'] and st['crc']==prior);check('old_job_cannot_be_cancelled_after_hello',c.request('NN_CANCEL '+str(job))['code']=='E_TRANSFER');check('reconnect_actual_inference',n.infer([0,1],m)['exact'])
   # Stop all engines except a large Pixel buffer to force a real model rejection at the configured high test floor.
   s=Studio(c);s.pixel_generate(PixelConfig(width=128));original_floor=n.call('STATUS')['floor'];n.call('SET floor 200000');v.upload(local,ns+'/candidate.nn05');response=c.request('NN_LOAD '+ns+'/candidate.nn05');check('unsafe_model_candidate_rejected',response['code']=='E_RESOURCE');check('resource_rejection_preserves_active_model',n.call('NN_STATUS')['crc']==prior);n.call('SET floor '+str(original_floor));original_floor=None;s.call('STOP pixelforge')
   n.call('STOP neural-lab');result['cleanup']=[n.call('STATUS') for _ in range(8)];check('neural_cleanup_heap_stable',max(x['heap'] for x in result['cleanup'])-min(x['heap'] for x in result['cleanup'])<1024);check('benchmark_allocator_integrity',all(x['heap_integrity'] for x in result['cleanup']))
   for name in ['model.nn05','candidate.nn05']:v.call('FV_DELETE '+ns+'/'+name)
   v.call('FV_DELETE '+ns)
  except Exception as ex:result['error']=repr(ex);save();raise
  finally:
   if original_floor is not None:
    try:c.request('SET floor '+str(original_floor))
    except Exception:pass
   c.close();save()
if __name__=='__main__':main()
