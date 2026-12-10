"""Local USB firmware operations. Imported content is data, never executable."""
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,sys,threading,time,uuid,queue,collections
from tools.hardware_diagnostic import detect_port

from .runtime import data_root,helper_command
ROOT=data_root()
SLOT=0x1d0000
LAYOUT='esp-os-4m-v1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')

def inspect_manifest(path):
 path=Path(path).resolve()
 if path.stat().st_size>65536:raise ValueError('Manifest too large')
 m=json.loads(path.read_text(encoding='utf-8'))
 if m.get('schema')!=1 or m.get('chip')!='esp32' or m.get('flash_bytes')!=4194304 or m.get('layout')!=LAYOUT:raise ValueError('Incompatible chip, Flash or unknown layout')
 if m.get('kind') not in ['esp-os','external']:raise ValueError('Unknown firmware kind')
 parts=m.get('components');out=[]
 if not isinstance(parts,list) or not 1<=len(parts)<=4:raise ValueError('Invalid component count')
 ranges=[]
 for c in parts:
  name=c.get('file','')
  if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,80}\.bin',name):raise ValueError('Unsafe component name')
  p=(path.parent/name).resolve()
  if p.parent!=path.parent or p.is_symlink():raise ValueError('Component outside package')
  off=c.get('offset');size=c.get('size')
  limits={0x1000:0x7000,0x8000:0x1000,0xe000:0x2000,0x10000:SLOT}
  if type(off)!=int or off not in limits or type(size)!=int or not 0<size<=limits[off]:raise ValueError('Unknown/oversized region')
  end=off+((size+4095)//4096)*4096
  if any(off<b and end>a for a,b in ranges):raise ValueError('Overlapping erase sectors')
  ranges.append((off,end))
  if p.stat().st_size!=size or sha(p)!=c.get('sha256'):raise ValueError('Component length/hash mismatch')
  if off in [0x1000,0x10000]:
   raw=p.read_bytes()
   if len(raw)<24 or raw[0]!=0xe9 or int.from_bytes(raw[12:14],'little')!=0:raise ValueError('Not an ESP32 image')
   from esptool.bin_image import LoadFirmwareImage
   image=LoadFirmwareImage('esp32',str(p));image.verify()
   if image.calculate_checksum()!=image.checksum:raise ValueError('Invalid image checksum')
   if getattr(image,'append_digest',False) and image.stored_digest!=image.calc_digest:raise ValueError('Invalid embedded image digest')
  out.append({**c,'path':str(p)})
 if not any(c['offset']==0x10000 for c in out):raise ValueError('Explicit app0 component required')
 return {**m,'components':out}

class Hub:
 def __init__(self,progress=lambda line:None,cancel=None):
  self.progress=progress;self.cancel=cancel or threading.Event();self.home=ROOT/'userdata/firmware-hub';self.home.mkdir(parents=True,exist_ok=True)
 def run(self,port,*args,reset=False):
  command=helper_command('esptool',['--chip','esp32','--port',port,'--baud','460800','--after','hard-reset' if reset else 'no-reset',*map(str,args)])
  process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',env={**os.environ,'PYTHONIOENCODING':'utf-8'},creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  lines=queue.Queue(maxsize=128);output_lines=collections.deque(maxlen=512)
  def drain():
   try:
    for line in process.stdout:lines.put(line)
   finally:lines.put(None)
  thread=threading.Thread(target=drain,daemon=True);thread.start();deadline=time.monotonic()+240
  while True:
   if time.monotonic()>deadline:
    process.kill();process.wait();raise RuntimeError('USB operation timed out; use ROM recovery before retrying')
   try:line=lines.get(timeout=.1)
   except queue.Empty:continue
   if line is None:break
   output_lines.append(line);self.progress(line.rstrip())
  returncode=process.wait(timeout=5);output=''.join(output_lines)
  (self.home/'diagnostic.log').open('a',encoding='utf-8').write(time.strftime('%Y-%m-%dT%H:%M:%S')+' '+str(args[0])+'\n'+output[-32768:]+'\n')
  self.progress(output[-8000:])
  if returncode:raise RuntimeError('esptool failed; see private diagnostic log. ROM recovery may be required.')
  return output
 def detect(self,port=None):
  port=port or detect_port();text=self.run(port,'flash-id');mac=re.search(r'MAC:\s*([0-9a-f:]{17})',text,re.I)
  if not mac or '4MB' not in text:raise ValueError('ESP32 identity/4MB Flash not established')
  # ESP32 ROM lacks GET_SECURITY_INFO. Read only its documented eFuse
  # status registers through the existing esptool target implementation.
  from esptool.cmds import detect_chip
  esp=detect_chip(port=port)
  try:
   if esp.CHIP_NAME!='ESP32' or esp.get_secure_boot_enabled() or esp.get_flash_encryption_enabled():raise ValueError('Unsupported chip or protected device')
   actual_mac=':'.join(f'{v:02x}' for v in esp.read_mac())
   if actual_mac!=mac.group(1).lower():raise ValueError('Device changed during detection')
   revision=esp.get_chip_revision()
  finally:esp._port.close()
  return {'port':port,'mac':actual_mac,'chip':'esp32','revision':revision,'flash_bytes':4194304,'secure_boot':False,'flash_encryption':False,'description':text[-4000:]}
 def import_package(self,path):
  m=inspect_manifest(path);dest=self.home/'library'/uuid.uuid4().hex;dest.mkdir(parents=True)
  for c in m['components']:shutil.copyfile(c['path'],dest/c['file'])
  for c in m['components']:c.pop('path')
  dump(dest/'manifest.json',m);inspect_manifest(dest/'manifest.json');return str(dest/'manifest.json')
 def export_package(self,path,destination):
  m=inspect_manifest(path);dest=Path(destination)
  if dest.exists():raise ValueError('Choose a new export directory')
  dest.mkdir(parents=True)
  for c in m['components']:shutil.copyfile(c['path'],dest/c['file']);c.pop('path')
  dump(dest/'manifest.json',m);inspect_manifest(dest/'manifest.json');return str(dest)
 def backup(self,device):
  if self.detect(device['port'])['mac']!=device['mac']:raise ValueError('Backup device changed')
  port=device['port'];folder=ROOT/'backups/firmware-hub'/uuid.uuid4().hex;folder.mkdir(parents=True)
  parts=[]
  for name,off,size in [('app0',0x10000,SLOT),('nvs',0x9000,0x5000),('littlefs',0x3b0000,0x40000),('boot',0x1000,0x8000),('ota',0xe000,0x2000)]:
   if self.cancel.is_set():raise RuntimeError('Cancelled before writing; backup incomplete')
   p=folder/(name+'.bin');self.progress('Reading and verifying '+name)
   self.run(port,'read-flash',hex(off),hex(size),p)
   self.run(port,'verify-flash',hex(off),p)
   parts.append({'file':p.name,'offset':off,'size':size,'sha256':sha(p)})
  value={'schema':'private-recovery-1','device':device,'components':parts,'verified':True};dump(folder/'backup.json',value);return str(folder/'backup.json')
 def install(self,path,device):
  m=inspect_manifest(path)
  # Recheck the connected identity before any backup/write; no remote writes.
  actual=self.detect(device['port'])
  if actual['mac']!=device['mac']:raise ValueError('Device changed since preview')
  for c in m['components']:
   if c['offset']!=0x10000:self.run(device['port'],'verify-flash',hex(c['offset']),c['path'])
  backup=self.backup(device)
  if self.cancel.is_set():raise RuntimeError('Cancelled before write; verified backup retained')
  app=next(c for c in m['components'] if c['offset']==0x10000)
  if sha(app['path'])!=app['sha256']:raise ValueError('Image changed after preview/backup')
  entry={'operation':'install','manifest_sha256':sha(path),'backup':backup,'device':device,'status':'writing','time':time.time()};history=self.home/(uuid.uuid4().hex+'-history.json');dump(history,entry)
  try:
   self.progress('Writing app0. Cancellation is deferred until verification. Do not unplug USB.')
   self.run(device['port'],'write-flash','--flash-mode','dio','--flash-freq','40m','--flash-size','4MB','0x10000',app['path'])
   self.run(device['port'],'verify-flash','0x10000',app['path'])
   # Data must still match its verified private pre-install snapshot.
   b=json.loads(Path(backup).read_text())
   for c in b['components']:
    if c['file'] in ['nvs.bin','littlefs.bin']:self.run(device['port'],'verify-flash',hex(c['offset']),Path(backup).parent/c['file'])
   entry['status']='verified; healthy ESP OS boot still requires reconnect'
  except Exception:
   entry['status']='failed; explicit ROM recovery required';raise
  finally:dump(history,entry)
  return entry
 def restore(self,path,device):
  p=Path(path).resolve()
  if not p.is_relative_to((ROOT/'backups/firmware-hub').resolve()):raise ValueError('Only private local recovery backups supported')
  b=json.loads(p.read_text())
  if b.get('schema')!='private-recovery-1' or b.get('verified') is not True or b['device']['mac']!=device['mac']:raise ValueError('Recovery identity mismatch')
  expected={'app0.bin':(0x10000,SLOT),'nvs.bin':(0x9000,0x5000),'littlefs.bin':(0x3b0000,0x40000),'boot.bin':(0x1000,0x8000),'ota.bin':(0xe000,0x2000)}
  if len(b['components'])!=5 or {c['file'] for c in b['components']}!=set(expected):raise ValueError('Incomplete recovery set')
  for c in b['components']:
   f=p.parent/c['file']
   if (c['offset'],c['size'])!=expected[c['file']] or f.stat().st_size!=c['size'] or sha(f)!=c['sha256']:raise ValueError('Invalid recovery component')
  if self.detect(device['port'])['mac']!=device['mac']:raise ValueError('Device changed')
  # Preserve current data with another verified snapshot before replacing it.
  current=self.backup(device)
  if self.cancel.is_set():raise RuntimeError('Cancelled before recovery write')
  pairs=[]
  for c in b['components']:pairs.extend([hex(c['offset']),str(p.parent/c['file'])])
  self.run(device['port'],'write-flash',*pairs);self.run(device['port'],'verify-flash',*pairs)
  entry={'operation':'restore','backup':str(p),'pre_restore_backup':current,'status':'verified','time':time.time()};dump(self.home/(uuid.uuid4().hex+'-history.json'),entry);return entry
