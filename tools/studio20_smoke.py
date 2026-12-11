"""Targeted physical integration: owned FileVault fixtures, no firmware writes."""
from pathlib import Path
import sys,json,secrets,time,hashlib
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'tools')]
from validate_core import connect
from desktop.studio import Studio,BioConfig,PixelConfig
from desktop.filevault import FileVault,remote_path
from desktop.neural_client import NeuralClient
from desktop.neural_model import Model
label=sys.argv[1];assert label.isascii() and label.isalnum() and len(label)<=24
out=R/'data/phase20'/(label+'.json');assert not out.exists();result={'tests':[],'role':__doc__};owned=[];fixtures=[];folder='/p09'+secrets.token_hex(3)
def check(name,ok):result['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save();assert ok,name
def save():out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
with out.with_suffix('.jsonl').open('w',encoding='utf-8') as log:
 c=connect(log);s=Studio(c);v=FileVault(c)
 try:
  result['initial']=s.call('STATUS');c.request('STOP pixelforge');apps=s.call('APPS');check('no_preexisting_creative_runtime',not any(a['state']=='running' and a['id'] in ['filevault','biosim','pixelforge','neural-lab','image-ai'] for a in apps));check('healthy_actual_ESP32',result['initial']['heap_integrity'] and not result['initial']['safe_mode'])
  s.start('filevault');owned.append('filevault');before_dirs,before_files=v.walk();before={p:v.stat(p)['sha256'] for p in before_files};check('fixture_directory_unused',v.exists(folder) is None);v.call('FV_MKDIR '+folder)
  owned.append('biosim');s.bio_new(BioConfig(width=16,capacity=32,initial=8));s.bio_control('step',2);time.sleep(.1);crc=s.call('BIO_STATUS')['crc'];path=folder+'/world.bs04';s.bio_save(path);fixtures.append(path);s.bio_load(path);check('BioSim_FileVault_roundtrip',s.call('BIO_STATUS')['crc']==crc and v.stat(path)['size']>0)
  owned.append('pixelforge');frame=s.pixel_generate(PixelConfig(width=16));path=folder+'/pixels.px04';s.pixel_save(path);fixtures.append(path);check('PixelForge_FileVault_save',v.stat(path)['size']>len(frame['pixels']))
  n=NeuralClient(c);owned.append('neural-lab');path=folder+'/model.nn05';n.deploy(R/'data/phase05/native-export.nn05',path);fixtures.append(path);model=Model.decode((R/'data/phase05/native-export.nn05').read_bytes());check('NeuralLab_FileVault_deploy_and_infer',n.infer([0,1],model,1)['exact'])
  s.start('image-ai');owned.append('image-ai');s.call('IA_BIND '+secrets.token_hex(16));job=s.call('IA_NEW '+secrets.token_hex(16)+' 256,256,8,1,42,60');s.call('IA_BACKEND ON');s.call('IA_STATE '+str(job['id'])+' submitted:00000000-0000-4000-8000-000000000009');s.call('IA_STATE '+str(job['id'])+' completed:'+'c'*64);check('ImageAI_embedded_synthetic_coordination',s.call('IA_STATUS '+str(job['id']))['state']=='completed')
  result['coexistence']=s.call('STATUS');check('memory_reserves_intact',result['coexistence']['heap']>=65536 and result['coexistence']['largest']>=32768)
  for path in fixtures:v.call('FV_DELETE '+path)
  fixtures.clear();v.call('FV_DELETE '+folder);folder=None
  check('existing_user_files_preserved',{p:v.stat(p)['sha256'] for p in before_files}==before);check('no_fixture_left',set(v.walk()[1])==set(before_files));result['preserved_files']=len(before_files)
  for app in reversed(owned):s.call('STOP '+app)
  owned.clear();s.start('wifi');owned.append('wifi');s.start('remote-pc');owned.append('remote-pc');check('RemotePC_default_OFF',not s.call('RP_STATUS')['enabled'])
 except Exception as e:result['error']=str(e);raise
 finally:
  for p in fixtures:
   try:v.call('FV_DELETE '+p)
   except Exception:pass
  if folder:
   try:v.call('FV_DELETE '+folder)
   except Exception:pass
  for app in reversed(owned):
   try:s.call('STOP '+app)
   except Exception:pass
  result['final']=s.call('STATUS');c.close();save()
print(json.dumps({'tests':result['tests'],'final_heap':result['final']['heap'],'preserved_files':result.get('preserved_files')},indent=2))
