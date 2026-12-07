"""Real PySide6/NumPy/ESP32 workflow. No mocked device or training feed."""
import argparse,json,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from desktop.main import Window
from desktop.neural_model import Model
from desktop.neural_training import import_dataset

def main():
 p=argparse.ArgumentParser();p.add_argument('--label',default='desktop');p.add_argument('--stay',action='store_true');p.add_argument('--capture-stop');a=p.parse_args();D=ROOT/'data/phase05';path=D/(a.label+'.json')
 if not a.label.isascii() or not a.label.replace('-','').isalnum() or not 1<=len(a.label)<=12:raise ValueError('Short ASCII evidence label required')
 if path.exists():raise RuntimeError('Use a fresh desktop evidence label')
 app=QApplication(sys.argv);app.setStyle('Fusion');w=Window();w.show();page=w.neural_page;started=time.monotonic();last=started;action=started;stage=0;job=None;captured=False
 result={'tests':[],'jobs':[],'done':[],'intervals_ms':[],'local':[]};native={'jobs':[]};device_crc=None
 def save():path.write_text(json.dumps(result,indent=2),encoding='utf-8')
 def check(n,ok):
  result['tests'].append({'name':n,'status':'passed' if ok else 'failed'});save();print(n,bool(ok),flush=True)
  if not ok:raise AssertionError(n)
 def small(op,value):
  if op.startswith('bio_') and 'stats' in value:return {'stats':value['stats']}
  return value
 def received(op,payload):
  if not op.startswith(('neural_','bio_')):return
  entry={'operation':op,'job':payload['job'],'value':small(op,payload['value']),'seconds':time.monotonic()-started}
  if stage<50:result['jobs'].append(entry)
  elif not captured and op!='bio_frame':native['jobs'].append(entry);(D/'native-session.json').write_text(json.dumps(native,indent=2),encoding='utf-8')
 def done(d):
  if stage<50:result['done'].append(d)
 w.worker.studio_result.connect(received);w.worker.studio_done.connect(done)
 def latest(op):return next((x['value'] for x in reversed(result['jobs']) if x['operation']==op),None)
 def new_result(op,after):return next((x for x in reversed(result['jobs']) if x['operation']==op and x['seconds']>after-started),None)
 def tick():
  nonlocal stage,last,action,job,captured,device_crc
  now=time.monotonic()
  if stage<50:result['intervals_ms'].append((now-last)*1000)
  last=now
  try:
   if stage<50 and now-started>240:raise TimeoutError('Native workflow deadline')
   if stage==0:w.worker.submit(('connect',None));stage=1
   elif stage==1 and w.online and w.current_status:
    check('native_05_connected',w.current_status['firmware']=='0.5.0');w.nav.setCurrentRow(6);check('neural_page_navigation',w.pages.currentIndex()==11);page.name.setText('gui_xor');page.build();check('native_network_creation',page.model.topology==[2,8,2]);page.data=import_dataset(ROOT/'examples/neural/xor.json');page.refresh_data();check('native_dataset_import_preview',page.preview.rowCount()==80 and page.preview.columnCount()==3);page.epochs.setValue(10000);page.start_training();action=now;stage=2
   elif stage==2 and now-action>.2:page.cancel_local();stage=3
   elif stage==3 and page.training_result and page.training_result['cancelled'] and not page.local_job.isRunning():
    check('native_training_cancellation',True);page.build();page.epochs.setValue(450);page.start_training();stage=4
   elif stage==4 and page.training_result and not page.training_result['cancelled'] and not page.local_job.isRunning():
    check('native_numpy_training',page.training_result['test']['accuracy']>=.95);result['local'].append({'training':page.training_result});page.mode.setCurrentIndex(1);page.convert();stage=5
   elif stage==5 and page.model.mode==1 and not page.local_job.isRunning():
    check('native_quantization_workflow',page.model.mode==1);result['local'].append({'quantization':json.loads(page.local_status.toPlainText())});page.remote.setText('/gui05-'+a.label+'.nn05');page.deploy();action=now;stage=6
   elif stage==6 and new_result('neural_deploy',action):
    value=latest('neural_deploy');check('native_actual_deployment',value['status']['loaded'] and value['status']['mode']==1);page.tabs.setCurrentIndex(4);page.manual.setText('0,1');page.repeat.setValue(100);page.execute();action=now;stage=7
   elif stage==7 and new_result('neural_infer',action):
    value=latest('neural_infer');check('native_embedded_inference_tensors',value['origin']=='ESP32' and value['exact'] and value['status']['completed']==100);check('native_classification_score_label',json.loads(page.output.toPlainText())['predicted_class']==1 and 'not probabilities' in json.loads(page.output.toPlainText())['score_semantics']);page.batch_infer();action=now;stage=8
   elif stage==8 and new_result('neural_batch',action):
    check('native_physical_batch',len(latest('neural_batch')['results'])==8 and all(r['exact'] for r in latest('neural_batch')['results']));page.set_model(page.fp);page.remote.setText('/gui05-'+a.label+'-fp.nn05');page.deploy();action=now;stage=9
   elif stage==9 and new_result('neural_deploy',action):
    check('native_model_switching',latest('neural_deploy')['status']['mode']==0);device_crc=latest('neural_deploy')['status']['crc'];page.repeat.setValue(1);page.manual.setText('1,0');page.execute();action=now;stage=10
   elif stage==10 and new_result('neural_infer',action):
    check('native_fp32_comparison',latest('neural_infer')['raw_max_difference']<2e-5);page.repeat.setValue(10000);job=page.job('neural_infer',{'model':str(page.current_file),'values':[0,1],'repeat':10000});action=now;stage=11
   elif stage==11 and now-action>.3:w.worker.cancel_current();stage=12
   elif stage==12 and any(x['job']==job for x in result['done']):
    check('native_physical_cancel',any(x['job']==job and x['status'].startswith('E_CANCELLED') for x in result['done']));export=D/'gui-export.nn05';export.write_bytes(page.model.encode());page.set_model(Model.decode(export.read_bytes()));check('native_model_export_import',int.from_bytes(page.model.encode()[12:16],'little')==device_crc);job=page.job('neural_load',{'path':'/missing-neural05.nn05'});stage=13
   elif stage==13 and any(x['job']==job for x in result['done']):
    check('native_deployment_error_displayed',any(x['job']==job and x['status'].startswith('E_NOT_FOUND') for x in result['done']));w.worker.submit(('disconnect',));stage=14
   elif stage==14 and not w.online:
    check('native_disconnect_clears_live_metrics',page.device_status.toPlainText().startswith('Offline') and page.output.toPlainText().startswith('Offline') and all(v.text()=='—' for v in w.values.values()));w.worker.submit(('connect',None));stage=15;action=now
   elif stage==15 and w.online and now-action>1:
    page.job('neural_status');stage=16;action=now
   elif stage==16 and new_result('neural_status',action):
    check('native_reconnect_keeps_model',latest('neural_status')['crc']==device_crc);page.repeat.setValue(1);page.execute();stage=17;action=now
   elif stage==17 and new_result('neural_infer',action):
    check('native_reconnected_physical_inference',latest('neural_infer')['origin']=='ESP32');w.nav.setCurrentRow(7);bio=w.bio_page;bio.capacity.setValue(64);bio.initial.setValue(16);bio.policy.setCurrentIndex(1);bio.environment.setCurrentIndex(4);bio.mutation.setValue(1000);bio.regeneration.setValue(32);bio.new_world(confirm=False);stage=18;action=now
   elif stage==18 and new_result('bio_new',action):
    check('native_neural_biosim_creation',w.bio_page.current['stats']['neural']);w.bio_page.control('run',20);stage=19;action=now
   elif stage==19 and now-action>1 and w.bio_page.current['stats']['tick']>0:
    w.bio_page.control('pause');stage=19.5;action=now
   elif stage==19.5 and new_result('bio_control',action) and not w.bio_page.current['stats']['running']:
    bio=w.bio_page;o=bio.current['view']['organisms'][0];bio.select(o['x'],o['y']);stage=20;action=now
   elif stage==20 and new_result('bio_inspect',action):w.bio_page.inspect_genome();stage=21;action=now
   elif stage==21 and new_result('bio_genome',action):
    check('native_neural_genotype_inspection',len(latest('bio_genome')['weights'])==56 and len(latest('bio_genome')['outputs'])==4);check('native_gui_responsive',max(result['intervals_ms'][3:])<1500 and w.frames>500);result['seconds']=now-started;result['heartbeat_ticks']=w.frames;save();w.nav.setCurrentRow(6);page.tabs.setCurrentIndex(4);stage=50;print('READY FOR NATIVE INPUT',flush=True)
    if not a.stay:w.close();app.quit()
   if stage==50 and a.capture_stop and Path(a.capture_stop).exists() and not captured:
    captured=True;w.grab().save(str(D/'native-desktop.png'));ready={'tests':[{'name':'final_native_connected','status':'passed' if w.online else 'failed'},{'name':'final_watchdog_integrity','status':'passed' if w.current_status.get('watchdog') and w.current_status.get('heap_integrity') and not w.current_status.get('safe_mode') else 'failed'}],'status':w.current_status,'apps':w.app_data,'last_neural_result':page.last_device,'bio':w.bio_page.current['stats'] if w.bio_page.current else None,'device':w.device.text()};(D/'final-readiness.json').write_text(json.dumps(ready,indent=2),encoding='utf-8');timer.stop()
  except Exception as ex:result['error']=repr(ex);save();w.close();app.quit()
 timer=QTimer();timer.timeout.connect(tick);timer.start(100);app.exec()
 if stage!=50:result.setdefault('error','Incomplete GUI acceptance before READY');save()
 return int('error' in result)
if __name__=='__main__':sys.exit(main())
