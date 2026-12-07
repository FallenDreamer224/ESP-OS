"""Real owned generation across intentional process termination/USB reconnect; fresh label and installed illustrious checkpoint required."""
from pathlib import Path
import sys,json,os,subprocess
r=Path(__file__).resolve().parents[1];sys.path[:0]=[str(r),str(r/'tools')]
from validate_core import connect
from desktop.comfy_bridge import Comfy
from desktop.image_jobs import Coordinator
from desktop.protocol import ProtocolError
import argparse
p=argparse.ArgumentParser();p.add_argument('--label',required=True);p.add_argument('--mode',choices=['start','resume']);a=p.parse_args()
if not a.label.isascii() or not a.label.replace('-','').isalnum() or len(a.label)>16:raise ValueError('Fresh short ASCII label required')
d=r/'data/phase06'/a.label;d.mkdir(exist_ok=True)
def run(mode):
 with (d/(mode+'-serial.jsonl')).open('w',encoding='utf-8',buffering=1) as e:
  c=connect(e)
  def device(cmd,allowed=('OK',)):
   v=c.request(cmd)
   if v['code'] not in allowed:raise ProtocolError(v['code'],cmd.split()[0])
   return v['data']
  manager=Coordinator(device,Comfy(),r/'userdata/image-ai'/a.label)
  if mode=='start':
   device('STOP image-ai',allowed=('OK','E_STATE'));cfg={'checkpoint':'illustriousXL11_v11.safetensors','positive':'a small green plant, simple illustration','negative':'text, watermark','width':256,'height':256,'steps':8,'cfg':5.,'sampler':'euler','scheduler':'normal','batch':1,'seed':47};row=manager.create(cfg)
   def lost(event):
    if row.get('backend_id'):
     (d/'before.json').write_text(json.dumps(row,indent=2),encoding='utf-8');c.close();e.flush();os._exit(23)
   manager.execute(row,cfg,notify=lost);raise AssertionError('Process termination did not occur')
  else:
   row=manager.journal.jobs[-1];before=json.loads((d/'before.json').read_text(encoding='utf-8'));after=manager.execute(row,row['config'],resume=True);actual=manager.state(after);assert after['backend_id']==before['backend_id'] and after['state']==actual['state']=='completed';assert actual['detail']==after['outputs'][0]['sha256']
   result={'job':after,'device':actual,'tests':[{'name':'new_interpreter_resumes_same_backend_UUID','status':'passed'},{'name':'actual_USB_close_reconnect_HELLO_reconciliation','status':'passed'},{'name':'recovered_real_output_matches_device_SHA','status':'passed'}]};(d/'results.json').write_text(json.dumps(result,indent=2),encoding='utf-8');device('STOP image-ai',allowed=('OK','E_STATE'));c.close()
if a.mode:run(a.mode)
else:
 assert not (d/'before.json').exists();assert subprocess.run([sys.executable,__file__,'--label',a.label,'--mode','start']).returncode==23;subprocess.run([sys.executable,__file__,'--label',a.label,'--mode','resume'],check=True);print('Actual interpreter restart / USB reconnect / same prompt recovery passed')
