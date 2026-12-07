"""One actual local ComfyUI generation through a physical ESP32. Close other serial clients."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from validate_core import connect
from desktop.comfy_bridge import Comfy
from desktop.image_jobs import Coordinator
from desktop.protocol import ProtocolError

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--label',required=True);p.add_argument('--checkpoint',required=True);p.add_argument('--address',default='http://127.0.0.1:8188');p.add_argument('--seed',type=int,default=42);a=p.parse_args()
 if not a.label.isascii() or not a.label.replace('-','').isalnum() or len(a.label)>16:raise ValueError('Fresh short ASCII label required')
 d=ROOT/'data/phase06'/a.label;d.mkdir(parents=True,exist_ok=True);target=d/'generation.json'
 if target.exists():raise ValueError('Preserve existing evidence; choose fresh label')
 config={'checkpoint':a.checkpoint,'positive':'a tiny red robot tending a green plant, simple illustration','negative':'text, watermark','width':256,'height':256,'steps':8,'cfg':5.,'sampler':'euler','scheduler':'normal','batch':1,'seed':a.seed}
 record={'role':'REAL host diffusion; physical ESP32 coordination','build':json.loads((ROOT/'builds/core/sha256.json').read_text(encoding='utf-8'))}
 with (d/'serial.jsonl').open('w',encoding='utf-8') as evidence:
  c=connect(evidence)
  def device(command,allowed=('OK',)):
   response=c.request(command)
   if response['code'] not in allowed:raise ProtocolError(response['code'],command.split()[0])
   return response['data']
  try:
   backend=Comfy(a.address);caps=backend.discover();record['discovery_seconds']=caps['seconds'];coordinator=Coordinator(device,backend,ROOT/'userdata/image-ai'/a.label)
   row=coordinator.create(config);record['job']=coordinator.execute(row,config);record['device']=coordinator.state(row)
   assert record['job']['state']==record['device']['state']=='completed';assert record['device']['detail']==row['outputs'][0]['sha256']
   record['tests']=[{'name':'real_output_matches_physical_job','status':'passed'}]
  except Exception as ex:record['error']=repr(ex);record['tests']=[{'name':'real_generation','status':'failed'}];raise
  finally:
   c.close();target.write_text(json.dumps(record,indent=2),encoding='utf-8')
 print(json.dumps(record,indent=2))
if __name__=='__main__':main()
