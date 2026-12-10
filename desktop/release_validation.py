"""Fixed opt-in release checks. Never executed during ordinary startup."""
from pathlib import Path
import json,sys,time,traceback,hashlib,os,threading,secrets
from .runtime import VERSION,asset_root,data_root,frozen,helper_command

def save(path,data):Path(path).write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')

def software(out):
 from .firmware_hub import inspect_manifest
 from .remote_guard_link import ReleaseGuard
 from PySide6.QtWidgets import QApplication
 from .main import Window
 from .shell_ui import open_hardware
 import numpy,PIL,serial,psutil,requests,esptool
 app=QApplication.instance() or QApplication([])
 record={'mode':'frozen software checks','frozen':frozen(),'version':VERSION,'tests':[]}
 def check(name,ok):
  record['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save(out,record)
  if not ok:raise AssertionError(name)
 check('standalone_frozen',frozen())
 check('external_writable_data',not data_root().is_relative_to(Path(sys.executable).parent))
 check('approved_recovery_library',len(inspect_manifest(data_root()/'userdata/firmware-hub/library/repair071b/manifest.json')['components'])==4)
 check('window_icon',(asset_root()/'assets/esp_os.ico').is_file())
 # Real private pipe protocol. No held input is sent in this software check.
 guard=ReleaseGuard();start=time.monotonic();guard.start()
 try:
  guard.wait_ready();record['guard_ready_seconds']=time.monotonic()-start;guard.arm(0)
  check('frozen_guard_ready_and_zero_mask_ACK',True)
 finally:guard.stop()
 import subprocess
 p=subprocess.run(helper_command('esptool',['version']),capture_output=True,encoding='utf-8',errors='replace',timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
 check('frozen_esptool',p.returncode==0 and '5.7' in p.stdout)
 record['esptool']=p.stdout.strip()
 save(out,record)

def device(out):
 from .protocol import Client,SerialTransport
 from .studio import Studio,BioConfig,PixelConfig,export_image
 from .filevault import FileVault
 from .neural_client import NeuralClient
 from .neural_model import Model
 from .comfy_bridge import Comfy
 import numpy as np
 record={'mode':'actual frozen device components','tests':[]};c=None;owned=[];files=[];folder='/p10'+secrets.token_hex(3)
 def check(name,ok):
  record['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save(out,record)
  if not ok:raise AssertionError(name)
 try:
  for i in range(5):
   try:c=Client(SerialTransport());record['hello']=c.hello();break
   except Exception:
    if c:c.close()
    if i==4:raise
    time.sleep(1)
  s=Studio(c);v=FileVault(c);record['initial']=s.call('STATUS')
  check('actual_ESP32_healthy',record['initial']['heap_integrity'] and not record['initial']['safe_mode'] and record['initial']['flash']==4194304)
  apps=s.call('APPS');check('no_existing_creative_runtimes',not any(a['state']=='running' and a['id'] in ['filevault','biosim','pixelforge','neural-lab','image-ai'] for a in apps))
  s.start('filevault');owned.append('filevault');dirs,beforefiles=v.walk();before={p:v.stat(p)['sha256'] for p in beforefiles}
  record['preserved_files']=len(before);check('unused_fixture',v.exists(folder) is None);v.call('FV_MKDIR '+folder)
  # Same validated upload/readback path used by model deployment below.
  model=Model('ReleaseFixture',[np.array([[1,0],[0,1]],np.float32)],[np.zeros(2,np.float32)],[0],np.zeros(2,np.float32),np.ones(2,np.float32))
  local=data_root()/'userdata/release-fixture.nn05';local.write_bytes(model.encode());path=folder+'/model.nn05';files.append(path)
  n=NeuralClient(c);owned.append('neural-lab');n.deploy(local,path);check('FileVault_upload_download_integrity',v.stat(path)['sha256']==hashlib.sha256(local.read_bytes()).hexdigest())
  inference=n.infer([.25,.75],model,3);record['inference']=inference;check('NeuralLab_physical_inference',inference['comparison_passed'])
  owned.append('biosim');s.bio_new(BioConfig(width=16,capacity=32,initial=8));s.bio_control('step',2);time.sleep(.1)
  path=folder+'/world.bs04';files.append(path);crc=s.call('BIO_STATUS')['crc'];s.bio_save(path);s.bio_load(path);check('BioSim_FileVault_roundtrip',s.call('BIO_STATUS')['crc']==crc)
  s.call('STOP biosim');owned.remove('biosim');s.call('NN_UNLOAD')
  owned.append('biosim');s.bio_new(BioConfig(width=16,capacity=32,initial=8),neural=True);s.bio_control('step',2);time.sleep(.15);record['neural_bio']=s.call('BIO_STATUS');check('BioSim_neural_mode',record['neural_bio']['neural'] and record['neural_bio']['policy_evaluations']>0)
  owned.append('pixelforge');frame=s.pixel_generate(PixelConfig(width=16));png=data_root()/'userdata/release-pixels.png';export_image(frame,png);check('PixelForge_embedded_generation_and_PNG',png.stat().st_size>0)
  s.start('image-ai');owned.append('image-ai');s.call('IA_BIND '+secrets.token_hex(16));record['image_ai_status']=s.call('IA_LIST');check('ImageAI_embedded_service',True)
  try:
   info=Comfy('http://127.0.0.1:8188').discover();record['comfy']={'status':'passed','checkpoints_available':len(info.get('checkpoints',[])),'discovery_seconds':info.get('seconds')}
  except Exception as exc:record['comfy']={'status':'blocked','reason':str(exc)}
  record['coexistence']=s.call('STATUS');check('resource_reserves',record['coexistence']['heap']>=65536 and record['coexistence']['largest']>=32768)
  for path in files:v.call('FV_DELETE '+path)
  files.clear();v.call('FV_DELETE '+folder);folder=None
  check('all_existing_files_preserved',{p:v.stat(p)['sha256'] for p in beforefiles}==before)
  check('no_remote_fixture_left',set(v.walk()[1])==set(beforefiles))
  local.unlink();png.unlink()
 except Exception as exc:record['error']=str(exc);record['traceback']=traceback.format_exc()
 finally:
  if c:
   for path in files:
    try:v.call('FV_DELETE '+path)
    except Exception:pass
   if folder:
    try:v.call('FV_DELETE '+folder)
    except Exception:pass
   for name in reversed(owned):
    try:s.call('STOP '+name)
    except Exception:pass
   try:record['final']=s.call('STATUS')
   except Exception:pass
   c.close()
  save(out,record)

def ui(out,acceptance=False):
 from .release_observer import run
 run(out,acceptance)

def guard_crash(out):
 from PySide6.QtWidgets import QApplication,QPushButton,QVBoxLayout,QLabel
 from PySide6.QtCore import QTimer
 from .remote_page import Sandbox
 from .remote_windows import WindowsInput,user
 app=QApplication([]);w=Sandbox();w.setWindowTitle('ESP OS · Packaged guard crash validation');adapter=WindowsInput()
 w.layout().addWidget(QLabel('Local opt-in: hold Shift in THIS isolated window, then terminate this process. Independent guard must release it.'))
 b=QPushButton('Run approved isolated Shift / parent-exit check');w.layout().addWidget(b)
 def crash():
  try:
   adapter.approve(int(w.winId()),'sandbox',sandbox=True);adapter.guard.start();adapter.guard.wait_ready();adapter.perform('kdown','shift')
   held=bool(user.GetAsyncKeyState(16)&0x8000)
   save(out,{'frozen':frozen(),'parent_pid':os.getpid(),'guard_pid':adapter.guard.process.pid,'Shift_physically_held_before_parent_exit':held,'guard_ready':True,'parent_exit_code':73,'exit_monotonic':time.monotonic()})
   if not held:adapter.release();return
   os._exit(73)
  except Exception as exc:
   adapter.release();save(out,{'error':str(exc),'traceback':traceback.format_exc()})
 b.clicked.connect(crash);w.show();app.exec()

def dispatch(args):
 if len(args)!=2 or args[0] not in ['--self-test','--device-self-test','--ui-self-test','--acceptance','--guard-crash-check']:
  raise SystemExit('Supported fixed checks: --self-test / --device-self-test / --ui-self-test / --acceptance OUTPUT.json')
 out=Path(args[1]).resolve()
 if out.exists():raise SystemExit('Preserve previous validation evidence; choose a new output file')
 out.parent.mkdir(parents=True,exist_ok=True)
 try:{'--self-test':software,'--device-self-test':device,'--ui-self-test':ui,'--acceptance':lambda p:ui(p,True),'--guard-crash-check':guard_crash}[args[0]](out)
 except Exception as exc:save(out,{'error':str(exc),'traceback':traceback.format_exc()});raise
