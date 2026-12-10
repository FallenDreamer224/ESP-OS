"""Physical Phase0.7.1 USB-only regressions. Never changes laptop networking or injects OS input."""
import argparse,json,secrets,statistics,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from validate_core import connect
from desktop.studio import Studio,BioConfig,PixelConfig
from desktop.neural_client import NeuralClient
from desktop.neural_model import Model
from desktop.filevault import FileVault,digest_file
from desktop.comfy_bridge import Comfy,ComfyError
from desktop.remote_wire import decode_tick
from desktop.remote_diagnostics import decode_diagnostics

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--label',required=True);parser.add_argument('--soak',type=int,default=60);a=parser.parse_args();assert a.label.isascii() and a.label.isalnum() and len(a.label)<=16 and 0<=a.soak<=300
 folder=ROOT/'data/phase07'/a.label;folder.mkdir(exist_ok=True);target=folder/'results.json';assert not target.exists();record={'role':__doc__,'build':json.loads((ROOT/'builds/core/sha256.json').read_text()),'tests':[],'snapshots':[],'lifecycle_heap':[],'tick_ms':[],'laptop_network_operations':0};original_floor=None;owned=[]
 def save():target.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
 def check(name,ok,detail=None):record['tests'].append({'name':name,'status':'passed' if ok else 'failed','detail':detail});save();assert ok,name
 with (folder/'serial.jsonl').open('w',encoding='utf-8') as evidence:
  c=connect(evidence)
  def rpc(command,expected='OK'):
   value=c.request(command);check(command.split()[0]+'_'+expected,value['code']==expected);return value['data']
  def snapshot(stage):
   value=rpc('STATUS');record['snapshots'].append({'stage':stage,**value});check(stage+'_healthy',value['heap_integrity'] and value['watchdog'] and not value['safe_mode'] and value['heap']>=65536 and value['largest']>=32768);return value
  try:
   initial=snapshot('initial');original_floor=initial['floor'];apps=rpc('APPS');busy=[row['id'] for row in apps if row['id'] in ['biosim','pixelforge','neural-lab','image-ai','filevault'] and row['state']=='running'];check('preserve_existing_creative_runtime',not busy,busy)
   for app in ['remote-pc','wifi']:c.request('STOP '+app)
   snapshot('radio_off');rpc('START wifi');snapshot('AP_only');owned=['wifi']
   for index in range(20):
    rpc('START remote-pc');owned.append('remote-pc');check('lifecycle_default_OFF_'+str(index),not rpc('RP_STATUS')['enabled']);http=rpc('RP_HTTP');check('stream_default_OFF_'+str(index),not http['stream']['active'] and http['sockets']<=4);check('AP_20MHz_'+str(index),http['radio']['bandwidth_enum']==1);rpc('STOP remote-pc');owned.remove('remote-pc');record['lifecycle_heap'].append(rpc('STATUS')['heap'])
   check('repeated_lifecycle_cleanup_bounded',max(record['lifecycle_heap'][3:])-min(record['lifecycle_heap'][3:])<=4096)
   rpc('START remote-pc');owned.append('remote-pc');snapshot('AP_remote_idle');diag=decode_diagnostics(rpc('RP_DIAG'));check('bounded_numeric_diagnostic_schema',diag['schema']==1 and len(diag['samples'])<=8);rpc('RP_DIAG extra','E_INPUT');key=secrets.token_hex(16);enabled=rpc('RP_ENABLE '+key+' 32,60');check('single_use_code_shape',len(enabled['pairing_code'])==6 and enabled['pairing_code'].isdigit() and enabled['pairing_ttl']==60);rpc('RP_TICK '+'0'*32+' -','E_OWNER');rpc('RP_ALLOW '+key+' 0,32,30','E_VALUE');rpc('RP_TICK '+key,'E_INPUT');rpc('RP_TICK '+key+' 1,BOGUS','E_VALUE');rpc('RP_TICK '+key+' 1,OK','E_STATE')
   for index in range(100):
    started=time.monotonic();value=decode_tick(rpc('RP_TICK '+key+' -'));record['tick_ms'].append((time.monotonic()-started)*1000);check('unpaired_tick_no_action_'+str(index),value['enabled'] and not value['active'] and value['action'] is None)
   for index in range(8):rpc('RP_APP '+key+f' {index:08x}:Fixture_{index}')
   rpc('RP_APP '+key+' deadbeef:OverflowFixture','E_QUEUE_FULL');rpc('RP_TELEM '+key+' '+','.join(['-1']*12));rpc('RP_TELEM '+key+' 1,2','E_VALUE');time.sleep(1.65);expired=decode_tick(rpc('RP_TICK '+key+' -'));check('host_lease_expires_without_poll',not expired['enabled'] and expired['reason']=='host_heartbeat_expired');rpc('RP_ENABLE '+key+' 32,60');c.hello();check('HELLO_invalidates_authorization',not rpc('RP_STATUS')['enabled']);rpc('RP_TICK '+key+' -','E_OWNER')
   # Actual prior-application regressions, all over trusted USB. No host control
   # grant is active during Flash writes, inference, or resource tests.
   s=Studio(c);owned.extend(['biosim','pixelforge','filevault','neural-lab','image-ai']);s.bio_new(BioConfig(width=32,capacity=64,initial=16));check('BioSim_rule_world_on_ESP32',not s.call('BIO_STATUS')['neural']);frame=s.bio_control('step',20);rule=frame['stats'];deadline=time.monotonic()+3
   while rule['tick']<20 and time.monotonic()<deadline:
    time.sleep(.01);rule=s.call('BIO_STATUS')
   check('BioSim_rule_20_actual_steps',rule['tick']==20,{'actual_completed_tick':rule['tick'],'note':'BIO_STEP acknowledges scheduling; completion is polled without resending the mutation'});s.bio_new(BioConfig(width=32,capacity=64,initial=16),True);check('BioSim_neural_world_on_ESP32',s.call('BIO_STATUS')['neural']);check('PixelForge_on_ESP32',s.pixel_generate(PixelConfig(width=32))['metadata']['origin']=='ESP32');s.start('filevault');s.start('neural-lab');n=NeuralClient(c);n.call('NN_LOAD /native-05-xor.nn05');model=Model.decode((ROOT/'data/phase05/native-export.nn05').read_bytes());check('NeuralLab_100_exact_device_inferences',n.infer([0,1],model,100)['exact'])
   vault=FileVault(c);source=folder/'fixture.bin';source.write_bytes(bytes(range(256))*2);remote='/p07usb-'+a.label+'.bin';check('FileVault_destination_unused',vault.exists(remote) is None);up=vault.upload(source,remote);down=vault.download(remote,folder/'download.bin');check('FileVault_SHA_roundtrip',up['sha256']==down['sha256']==digest_file(source));vault.call('FV_DELETE '+remote);check('FileVault_fixture_removed',vault.exists(remote) is None)
   s.start('image-ai');s.call('IA_BIND '+secrets.token_hex(16));job=s.call('IA_NEW '+secrets.token_hex(16)+' 256,256,8,1,42,60');s.call('IA_BACKEND ON');s.call('IA_STATE '+str(job['id'])+' submitted:00000000-0000-4000-8000-000000000001');s.call('IA_STATE '+str(job['id'])+' completed:'+'a'*64);check('ImageAI_actual_embedded_queue_fixture',s.call('IA_STATUS '+str(job['id']))['state']=='completed');record['coexistence']=snapshot('modest_coexistence');
   try:
    record['backend_discovery']=bool(Comfy().discover()['checkpoints']);check('existing_Comfy_discovery',record['backend_discovery'])
   except ComfyError:
    record['backend_discovery']=False;record['tests'].append({'name':'optional_existing_Comfy_discovery','status':'skipped','detail':'Existing local backend unavailable; no backend was started. Embedded ImageAI coordination passed separately.'});save()

   for app in ['image-ai','neural-lab','filevault']:rpc('STOP '+app);owned.remove(app)
   rpc('STOP remote-pc');owned.remove('remote-pc');s.bio_new(BioConfig(width=128,capacity=1024,initial=128));crc=s.call('BIO_STATUS')['crc'];rpc('SET floor 200000');rpc('START remote-pc','E_RESOURCE');check('resource_rejection_preserves_world_CRC',s.call('BIO_STATUS')['crc']==crc);rpc('SET floor '+str(original_floor));rpc('STOP biosim');owned.remove('biosim');rpc('STOP pixelforge');owned.remove('pixelforge');rpc('START remote-pc');owned.append('remote-pc');check('resource_recovery_default_OFF',not rpc('RP_STATUS')['enabled']);snapshot('post_regression_idle')
   begin=time.monotonic();record['soak_samples']=[]
   while time.monotonic()-begin<a.soak:
    state=c.request('STATUS')['data'];record['soak_samples'].append(state);check('USB_soak_'+str(len(record['soak_samples'])),state['heap_integrity'] and state['watchdog'] and not state['safe_mode']);time.sleep(.5)
   record['soak_seconds']=time.monotonic()-begin
   if len(record['soak_samples'])>=10:check('soak_heap_bounded',max(v['heap'] for v in record['soak_samples'][-10:])-min(v['heap'] for v in record['soak_samples'][-10:])<=4096)
   record['HTTP']=rpc('RP_HTTP');check('no_network_control_authorization',not rpc('RP_STATUS')['enabled']);rpc('STOP remote-pc');owned.remove('remote-pc');rpc('STOP wifi');owned.remove('wifi');record['final']=snapshot('final_cleanup');record['tick_median_ms']=statistics.median(record['tick_ms']);record['tick_max_ms']=max(record['tick_ms']);record['measurement_boundary']='100 empty compact USB polls while unpaired, not action delivery or Windows execution';save()
  except Exception as ex:record['error']=repr(ex);save();raise
  finally:
   c.evidence=None
   if original_floor is not None:
    try:
     if c.request('STATUS')['data']['floor']!=original_floor:c.request('SET floor '+str(original_floor))
    except Exception:pass
   for app in reversed(owned):
    try:c.request('STOP '+app)
    except Exception:pass
   c.close();save()
 print('USB-only checks:',{status:sum(row['status']==status for row in record['tests']) for status in ['passed','failed','skipped','blocked']},'; no laptop network changes')
if __name__=='__main__':main()
