"""Loopback-only ComfyUI client. No downloads, shell execution or automatic retry."""
import hashlib,ipaddress,json,math,time,uuid
from pathlib import Path
from urllib.parse import urlsplit
import requests
from PIL import Image

CORE_NODES={'CheckpointLoaderSimple','CLIPTextEncode','EmptyLatentImage','KSampler','VAEDecode','SaveImage'}
class ComfyError(Exception):pass

def local_endpoint(value):
 p=urlsplit(value)
 if p.scheme!='http' or p.username or p.password or p.query or p.fragment or p.path not in ['', '/']:raise ValueError('Use a local HTTP backend origin without credentials or a path')
 if p.hostname=='localhost':host='127.0.0.1'
 else:
  try:
   address=ipaddress.ip_address(p.hostname)
   if not address.is_loopback:raise ValueError('Only loopback backends are supported')
   host='['+str(address)+']' if address.version==6 else str(address)
  except (TypeError,ValueError):raise ValueError('Only loopback backends are supported') from None
 port=p.port or 8188
 return f'http://{host}:{port}'

class Comfy:
 def __init__(self,address='http://127.0.0.1:8188'):
  self.address=local_endpoint(address);self.http=requests.Session();self.http.trust_env=False;self.info={}
 def request(self,path,body=None,limit=8*1024*1024,params=None):
  try:
   with self.http.request('GET' if body is None else 'POST',self.address+path,json=body,params=params,timeout=(3,10),allow_redirects=False,stream=True) as response:
    if 300<=response.status_code<400:raise ComfyError('Backend redirects are forbidden')
    response.raise_for_status();data=bytearray()
    for part in response.iter_content(65536):
     data.extend(part)
     if len(data)>limit:raise ComfyError('Backend response exceeded limit')
    return bytes(data)
  except requests.RequestException as ex:raise ComfyError(type(ex).__name__+': backend request failed; no automatic resend') from ex
 def json(self,path,body=None):
  raw=self.request(path,body)
  try:return json.loads(raw) if raw else {}
  except ValueError:raise ComfyError('Backend returned invalid JSON') from None
 def discover(self):
  start=time.monotonic();stats=self.json('/system_stats');nodes={}
  for name in CORE_NODES:nodes.update(self.json('/object_info/'+name))
  if not CORE_NODES<=nodes.keys():raise ComfyError('Required built-in diffusion nodes are missing')
  sampler=nodes['KSampler']['input']['required'];self.info={'stats':stats,'nodes':nodes,'checkpoints':nodes['CheckpointLoaderSimple']['input']['required']['ckpt_name'][0],'samplers':sampler['sampler_name'][0],'schedulers':sampler['scheduler'][0],'seconds':time.monotonic()-start,'targeted_cancel':'unknown until verified installed API supports prompt_id'}
  return self.info
 def workflow(self,config):
  if not self.info:self.discover()
  c=dict(config)
  for key in ['width','height','steps','batch','seed']:
   if isinstance(c[key],bool) or not isinstance(c[key],int):raise ValueError(key+' must be an integer')
  if any(x in c['checkpoint'].replace('\\','/').split('/') for x in ['..','.']) or ':' in c['checkpoint'] or c['checkpoint'].startswith(('/', '\\')) or c['checkpoint'] not in self.info['checkpoints'] or not c['checkpoint'].endswith('.safetensors'):raise ValueError('Select an installed compatible checkpoint')
  if c['sampler'] not in self.info['samplers'] or c['scheduler'] not in self.info['schedulers']:raise ValueError('Unsupported sampler or scheduler')
  if not all(64<=c[k]<=512 and c[k]%8==0 for k in ['width','height']) or not 1<=c['steps']<=100 or c['batch']!=1 or not 0<=c['seed']<=0xffffffff:raise ValueError('Use multiples of 8, 64–512 dimensions, 1–100 steps, batch 1 and a uint32 seed')
  if c['width']*c['height']>512*512:raise ValueError('4 GB VRAM safety preset limits generation to 512×512 pixels; smaller sizes recommended for SDXL')
  if not math.isfinite(c['cfg']) or not 0<=c['cfg']<=20:raise ValueError('CFG must be finite and between 0 and 20')
  for k in ['positive','negative']:
   if not isinstance(c[k],str) or len(c[k])>4096:raise ValueError('Prompt limit is 4096 characters')
  workflow={
   '1':{'class_type':'CheckpointLoaderSimple','inputs':{'ckpt_name':c['checkpoint']}},
   '2':{'class_type':'CLIPTextEncode','inputs':{'text':c['positive'],'clip':['1',1]}},
   '3':{'class_type':'CLIPTextEncode','inputs':{'text':c['negative'],'clip':['1',1]}},
   '4':{'class_type':'EmptyLatentImage','inputs':{'width':c['width'],'height':c['height'],'batch_size':c['batch']}},
   '5':{'class_type':'KSampler','inputs':{'model':['1',0],'positive':['2',0],'negative':['3',0],'latent_image':['4',0],'seed':c['seed'],'steps':c['steps'],'cfg':c['cfg'],'sampler_name':c['sampler'],'scheduler':c['scheduler'],'denoise':1.}},
   '6':{'class_type':'VAEDecode','inputs':{'samples':['5',0],'vae':['1',2]}},
   '7':{'class_type':'SaveImage','inputs':{'images':['6',0],'filename_prefix':'ESP_OS06'}}}
  self.validate_workflow(workflow);return workflow
 def validate_workflow(self,workflow):
  if not isinstance(workflow,dict) or not 1<=len(workflow)<=16:raise ValueError('Expected a bounded API workflow')
  for node in workflow.values():
   if not isinstance(node,dict) or node.get('class_type') not in CORE_NODES:raise ValueError('Only the reviewed built-in text-to-image node allowlist is supported')
   if not isinstance(node.get('inputs'),dict):raise ValueError('Invalid workflow inputs')
  # Imported documents remain inert: only the generated typed preset is submitted by this client.
  if len(json.dumps(workflow))>65536:raise ValueError('Workflow exceeds 64 KiB')
 def targeted_interrupt_supported(self):
  # This release enables targeted interruption only for the locally inspected source.
  # Different installs/backends require a new verification; no global fallback exists.
  import os
  try:
   evidence=json.loads((Path(__file__).resolve().parents[1]/'data/phase06/environment.json').read_text(encoding='utf-8'))
   installs=json.loads((Path(os.environ['APPDATA'])/'Comfy Desktop/installations.json').read_text(encoding='utf-8'))
   if self.json('/system_stats')['system']['comfyui_version']!='0.36.0':return False
   return any(hashlib.sha256((Path(x['installPath'])/'ComfyUI/server.py').read_bytes()).hexdigest()==evidence['api_source_sha256'] for x in installs if x.get('installPath'))
  except (OSError,KeyError,ValueError):return False
 def submit(self,workflow,client_id):
  self.validate_workflow(workflow)
  result=self.json('/prompt',{'prompt':workflow,'client_id':client_id})
  if result.get('error') or not result.get('prompt_id'):raise ComfyError('Workflow rejected by backend: '+str(result.get('error',{})))
  uuid.UUID(result['prompt_id']);return result
 def history(self,prompt_id):
  uuid.UUID(prompt_id);return self.json('/history/'+prompt_id).get(prompt_id)
 def queue(self):return self.json('/queue')
 def cancel_pending(self,prompt_id):
  uuid.UUID(prompt_id);queue=self.queue()
  if any(row[1]==prompt_id for row in queue.get('queue_pending',[])):
   self.json('/queue',{'delete':[prompt_id]});return True
  return False
 def interrupt(self,prompt_id,targeted_verified=False):
  if not targeted_verified:raise ComfyError('Running cancellation disabled: targeted interruption has not been verified for this backend; global interruption is never sent')
  uuid.UUID(prompt_id);self.json('/interrupt',{'prompt_id':prompt_id})
 def output(self,image,destination):
  filename=image.get('filename','');subfolder=image.get('subfolder','');kind=image.get('type','')
  if not filename or len(filename)>240 or any(c in filename for c in ['/','\\',':','\0']) or any(p in ['..','.'] for p in subfolder.replace('\\','/').split('/')) or subfolder.startswith(('/','\\')) or ':' in subfolder or kind!='output':raise ComfyError('Unsafe backend output descriptor')
  started=time.monotonic();raw=self.request('/view',limit=16*1024*1024,params={'filename':filename,'subfolder':subfolder,'type':kind});destination=Path(destination);destination.parent.mkdir(parents=True,exist_ok=True)
  import io
  with Image.open(io.BytesIO(raw)) as decoded:
   if decoded.format!='PNG' or decoded.width*decoded.height>4096*4096:raise ComfyError('Unexpected output image format or dimensions')
   decoded.verify()
  destination.write_bytes(raw)
  with Image.open(destination) as decoded:width,height=decoded.size
  return {'file':destination.name,'sha256':hashlib.sha256(raw).hexdigest(),'width':width,'height':height,'bytes':len(raw),'retrieval_seconds':time.monotonic()-started}

class Journal:
 """Atomic bounded private host history; never blindly replay uncertain submissions."""
 def __init__(self,root):self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True);self.path=self.root/'jobs.json';self.jobs=json.loads(self.path.read_text(encoding='utf-8')) if self.path.exists() else []
 def save(self):
  if len(self.jobs)>128:raise ValueError('History limit 128; export/remove old local entries first')
  temporary=self.path.with_suffix('.tmp');temporary.write_text(json.dumps(self.jobs,indent=2),encoding='utf-8');temporary.replace(self.path)
 def add(self,configuration,retain=True):
  if len(self.jobs)>=128:raise ValueError('History limit 128; export/remove old entries first')
  row={'version':1,'reference':uuid.uuid4().hex,'state':'local','created':time.time(),'config':dict(configuration) if retain else None,'prompt_retention':retain,'backend_id':None,'outputs':[]};self.jobs.append(row);self.save();return row
