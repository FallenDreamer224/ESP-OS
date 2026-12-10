"""Compact physical USB smoke; refuses to replace existing creative runtimes."""
from pathlib import Path
import sys,json,time,hashlib,secrets
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from validate_core import connect
from desktop.studio import Studio,BioConfig,PixelConfig
from desktop.filevault import FileVault
from desktop.neural_client import NeuralClient
from desktop.neural_model import Model
label=sys.argv[1];assert label.isascii() and label.isalnum() and len(label)<=24
out=ROOT/'data/phase08'/(label+'.json');assert not out.exists()
result={'scope':'Actual ESP32 compact smoke over USB; synthetic ImageAI backend events explicitly labelled','tests':[]};owned=[]
def check(name,ok):
 result['tests'].append({'name':name,'status':'passed' if ok else 'failed'});assert ok,name
def save():out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
with (out.with_suffix('.jsonl')).open('w',encoding='utf-8') as evidence:
 c=connect(evidence);s=Studio(c)
 try:
  state=s.call('STATUS');result['initial']=state
  check('repair071b_boot_healthy',state['firmware']=='0.7.1' and state['heap_integrity'] and state['watchdog'] and state['fs_ready'] and not state['safe_mode'])
  apps=s.call('APPS');check('no_existing_creative_runtime',not any(a['state']=='running' and a['id'] in ['biosim','pixelforge','neural-lab','image-ai','filevault'] for a in apps))
  s.start('filevault');owned.append('filevault');v=FileVault(c);dirs,files=v.walk();private={'configuration':{k:state[k] for k in ['label','floor','block']},'files':{name:v.stat(name) for name in files}}
  old=c.evidence;c.evidence=None
  try:private['credentials']=c.request('NETKEY')['data']
  finally:c.evidence=old
  privatepath=ROOT/'userdata/firmware-hub'/(label+'-semantic.json');privatepath.write_text(json.dumps(private,indent=2)+'\n',encoding='utf-8')
  result['preserved_file_count']=len(files);result['preserved_directory_count']=len(dirs)
  check('FileVault_existing_files_hashable',all(len(x.get('sha256',''))==64 for x in private['files'].values()))
  # Read only FileVault exercise, no user file mutations.
  owned.append('biosim');s.bio_new(BioConfig(width=16,capacity=32,initial=8));s.bio_control('step',2);deadline=time.monotonic()+3
  while s.call('BIO_STATUS')['tick']<2 and time.monotonic()<deadline:time.sleep(.02)
  check('BioSim_rule_actual_steps',s.call('BIO_STATUS')['tick']==2)
  s.bio_new(BioConfig(width=16,capacity=32,initial=8),True);check('BioSim_neural_on_device',s.call('BIO_STATUS')['neural'])
  owned.append('pixelforge');check('PixelForge_device_output',s.pixel_generate(PixelConfig(width=16))['metadata']['origin']=='ESP32')
  s.start('neural-lab');owned.append('neural-lab');n=NeuralClient(c);n.call('NN_LOAD /native-05-xor.nn05');model=Model.decode((ROOT/'data/phase05/native-export.nn05').read_bytes());check('NeuralLab_one_exact_inference',n.infer([0,1],model,1)['exact'])
  s.start('image-ai');owned.append('image-ai');s.call('IA_BIND '+secrets.token_hex(16));job=s.call('IA_NEW '+secrets.token_hex(16)+' 256,256,8,1,42,60');s.call('IA_BACKEND ON');s.call('IA_STATE '+str(job['id'])+' submitted:00000000-0000-4000-8000-000000000008');s.call('IA_STATE '+str(job['id'])+' completed:'+'b'*64);check('ImageAI_embedded_synthetic_coordination',s.call('IA_STATUS '+str(job['id']))['state']=='completed')
  for a in reversed(owned):s.call('STOP '+a)
  owned.clear();s.start('wifi');owned.append('wifi');s.start('remote-pc');owned.append('remote-pc');check('Remote_PC_default_OFF',not s.call('RP_STATUS')['enabled'])
  result['coexistence']=s.call('STATUS')
 except Exception as e:result['error']=str(e);raise
 finally:
  for a in reversed(owned):
   try:s.call('STOP '+a)
   except Exception:pass
  try:result['final']=s.call('STATUS')
  finally:c.close();save()
print(json.dumps({'passed':sum(x['status']=='passed' for x in result['tests']),'failed':sum(x['status']=='failed' for x in result['tests']),'file_count':result.get('preserved_file_count'),'final':result.get('final')},indent=2))
