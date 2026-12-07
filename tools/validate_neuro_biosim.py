"""Physical BioSim neural-policy validation and comparable rule/neural benchmarks."""
import argparse,json,struct,sys,time,zlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tools'))
from desktop.studio import Studio,BioConfig,PixelConfig
from desktop.neural_model import Model
from desktop.neural_client import NeuralClient
from desktop.filevault import FileVault
from validate_core import connect

def main():
 p=argparse.ArgumentParser();p.add_argument('--label',required=True);p.add_argument('--soak',type=int,default=30);a=p.parse_args();d=ROOT/'data/phase05'/a.label;d.mkdir(parents=True,exist_ok=True);output=d/'biosim.json'
 if output.exists():raise RuntimeError('Fresh evidence label required')
 result={'tests':[],'sizes':[],'comparison':[],'build':json.loads((ROOT/'builds/core/sha256.json').read_text())};namespace='/bio05-'+a.label
 def save():output.write_text(json.dumps(result,indent=2))
 def check(n,ok,detail=None):
  result['tests'].append({'name':n,'status':'passed' if ok else 'failed','detail':detail});save();print(n,bool(ok),flush=True)
  if not ok:raise AssertionError(n)
 with (d/'biosim.jsonl').open('w') as e:
  c=connect(e);s=Studio(c);v=FileVault(c)
  def step(n):
   s.call('BIO_STEP '+str(n));start=time.monotonic()
   while s.call('BIO_STATUS')['pending']:
    if time.monotonic()-start>90:raise TimeoutError('Bounded simulation step deadline')
    time.sleep(.02)
   return s.call('BIO_STATUS'),time.monotonic()-start
  def inspect(oid):return s.call('BIO_GENOME '+str(oid))
  def policy_check(g):
   w=np.asarray(g['weights'],np.int64);m=Model('policy',[w[:32].reshape(4,8),w[36:52].reshape(4,4)],[w[32:36]*127,w[52:56]*127],[1,0],np.zeros(8,np.float32),np.ones(8,np.float32),1,0,[-5,-5],[0,0]);check('neural_policy_matches_integer_reference',m.raw_trace(g['observations'])[-1].tolist()==g['outputs'])
  try:
   for app in ['biosim','pixelforge','neural-lab']:c.request('STOP '+app)
   s.start('filevault');check('fresh_neural_world_namespace',not v.exists(namespace));v.call('FV_MKDIR '+namespace)
   s.bio_new(BioConfig(width=32,capacity=32,initial=1,environment=3,food=0,hazards=0,regeneration=0),True);first=s.bio_frame();oid=first['view']['organisms'][0]['id'];before=s.call('BIO_INSPECT '+str(oid));policy_check(inspect(oid));step(1);after=s.call('BIO_INSPECT '+str(oid));check('neural_energy_rules_authoritative',after['energy']==before['energy']-1-before['metabolism']-int((after['x'],after['y'])!=(before['x'],before['y'])))
   cfg=BioConfig(width=32,capacity=64,initial=16,seed=99,environment=4,mutation=0,hazards=0,regeneration=32)
   first=s.bio_new(cfg,True);initial_crc=first['stats']['crc'];initial={o['lineage']:inspect(o['id'])['weights'] for o in first['view']['organisms']};second=s.bio_new(cfg,True);check('seeded_neural_genome_initialization',initial_crc==second['stats']['crc']);step(50);frame=s.bio_frame();check('neural_reproduction',frame['stats']['births']>0)
   for o in frame['view']['organisms'][:12]:
    g=inspect(o['id']);check('neural_weight_inheritance_without_mutation',g['weights']==initial[o['lineage']]);policy_check(g)
   check('neural_mutation_disabled',s.call('BIO_STATUS')['gene_mutations']==0)
   cfg.mutation=1000;s.bio_new(cfg,True);state,_=step(1200);check('neural_mutations_observed',state['gene_mutations']==state['births'] and state['gene_mutations']>100);check('neural_multi_generation',state['generation']>=3 and state['policy_evaluations']>1000)
   path=namespace+'/state.bsv';s.bio_save(path);saved=s.call('BIO_STATUS')['crc'];expected,_=step(100);s.bio_load(path);check('neural_save_crc',s.call('BIO_STATUS')['crc']==saved);actual,_=step(100);check('neural_deterministic_continuation',actual['crc']==expected['crc']);v.download(path,d/'example-neural.bsv',True)
   raw=(d/'example-neural.bsv').read_bytes();check('versioned_neural_save',raw[:4]==b'BS05');bad=bytearray(raw);bad[-1]=127;struct.pack_into('<I',bad,12,0);struct.pack_into('<I',bad,12,zlib.crc32(bad));(d/'bad.bsv').write_bytes(bad);v.upload(d/'bad.bsv',namespace+'/bad.bsv');previous=s.call('BIO_STATUS')['crc'];check('invalid_genome_rejected',c.request('BIO_LOAD '+namespace+'/bad.bsv')['code']=='E_SAVE');check('invalid_genome_preserves_world',s.call('BIO_STATUS')['crc']==previous)
   s.bio_save(namespace+'/config.bsc','config');s.bio_load(namespace+'/config.bsc');check('neural_configuration_load',s.call('BIO_STATUS')['neural'] and s.call('BIO_STATUS')['tick']==0);v.download(namespace+'/config.bsc',d/'example-neural.bsc',True)
   s.call('RESTART');time.sleep(2);c.close();c=connect(e);s=Studio(c);v=FileVault(c);s.bio_load(path);check('neural_restart_persistence',s.call('BIO_STATUS')['crc']==saved)
   legacy=ROOT/'examples/biosim/forest32.bsv';v.upload(legacy,namespace+'/legacy.bsv');s.bio_load(namespace+'/legacy.bsv');check('BS04_remains_compatible',not s.call('BIO_STATUS')['neural'] and s.call('BIO_STATUS')['crc']==int.from_bytes(legacy.read_bytes()[12:16],'little'))
   for width in [32,64,96,128]:
    s.bio_new(BioConfig(width=width,capacity=256,initial=128,seed=71,environment=4,mutation=150,regeneration=32,hazards=0),True);stats,seconds=step(400);frame=s.bio_frame();view=frame['view'];check('neural_population_and_occupancy',len(view['organisms'])==stats['population'] and len({o['cell'] for o in view['organisms']})==stats['population'] and stats['population']+stats['deaths']==128+stats['births']);check('neural_bounded_arena',stats['arena_bytes']==2*width*width+(width*width+7)//8+80*256);result['sizes'].append({'width':width,'seconds':seconds,'step_tps':400/seconds,'snapshot_bytes':view['transfer_bytes'],'transfer_seconds':view['transfer_seconds'],'stats':stats});save()
   s.bio_new(BioConfig(width=64,capacity=512,initial=64,hazards=0));previous=s.call('BIO_STATUS')['crc'];check('neural_capacity_limit_rejection',c.request('BIO_NEURAL ON')['code']=='E_VALUE');check('neural_capacity_rejection_preserves_world',s.call('BIO_STATUS')['crc']==previous)
   # The single neural creation command must preserve the entire old world on rejection.
   prior=s.call('BIO_STATUS')['crc'];check('atomic_neural_capacity_rejection',c.request('BIO_NEW '+BioConfig(width=64,capacity=512,initial=64).wire()+' NEURAL')['code']=='E_VALUE');check('atomic_capacity_preserves_original',s.call('BIO_STATUS')['crc']==prior)
   original_floor=s.call('STATUS')['floor']
   try:
    s.call('SET floor 200000');check('atomic_neural_allocation_rejection',c.request('BIO_NEW '+BioConfig(width=128,capacity=256,initial=128).wire()+' NEURAL')['code']=='E_RESOURCE');check('atomic_allocation_preserves_original',s.call('BIO_STATUS')['crc']==prior)
   finally:s.call('SET floor '+str(original_floor))
   for neural in [False,True]:
    s.bio_new(BioConfig(width=64,capacity=256,initial=64,seed=42,environment=4,mutation=150,regeneration=32,hazards=0),neural);stats,seconds=step(2000);result['comparison'].append({'neural':neural,'steps':2000,'seconds':seconds,'step_tps':2000/seconds,'stats':stats});save()
   s.bio_new(BioConfig(width=64,capacity=256,initial=128,seed=99,environment=4,mutation=250,regeneration=32,hazards=0,rate=50),True);s.call('BIO_RUN 50');boot=s.call('STATUS')['boots'];start=time.monotonic();history=[]
   while time.monotonic()-start<a.soak:history.append(s.call('BIO_STATUS'));time.sleep(1)
   s.call('BIO_PAUSE');final=s.call('BIO_STATUS');result['soak']={'seconds':time.monotonic()-start,'history':history,'final':final};check('neural_sustained_generations',final['generation']>=3 and final['births']>100 and final['deaths']>0 and final['gene_mutations']>0);check('neural_watchdog_integrity',s.call('STATUS')['boots']==boot and s.call('STATUS')['heap_integrity'])
   s.pixel_generate(PixelConfig(width=32));n=NeuralClient(c);n.deploy(ROOT/'examples/neural/xor-1.nn05',namespace+'/model.nn05');m=Model.decode((ROOT/'examples/neural/xor-1.nn05').read_bytes());r=n.infer([0,1],m,100);check('neural_bio_pixel_vault_coexistence',r['exact']);result['coexistence']=s.call('STATUS')
   for app in ['biosim','pixelforge','neural-lab']:s.call('STOP '+app)
   result['cleanup']=[s.call('STATUS') for _ in range(8)];check('neural_resource_cleanup',max(x['heap'] for x in result['cleanup'])-min(x['heap'] for x in result['cleanup'])<1024 and all(x['heap_integrity'] for x in result['cleanup']))
   for name in ['state.bsv','config.bsc','legacy.bsv','bad.bsv','model.nn05']:v.call('FV_DELETE '+namespace+'/'+name)
   v.call('FV_DELETE '+namespace)
  except Exception as ex:result['error']=repr(ex);save();raise
  finally:c.close();save()
if __name__=='__main__':main()
