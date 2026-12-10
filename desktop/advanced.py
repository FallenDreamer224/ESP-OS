"""ESP32 advanced rendering client; Windows assembles verified device crops only."""
from dataclasses import dataclass,asdict,replace
import hashlib,json,struct,time,zlib,tempfile
from pathlib import Path
from PIL import Image
from .protocol import ProtocolError

KINDS=['Characters','Equipment','Buildings','Nature','Seamless material','Isometric tile','Inventory']
SUBTYPES=[['Warrior','Mage','Elf','Orc','Robot','Astronaut','Slime','Fox'],['Sword','Axe','Staff','Shield','Helmet'],['Medieval house','Sci-fi facility','Isometric house'],['Tree','Broad-canopy tree','Rock'],['Surface'],['64 × 32 diamond'],['Potion','Gemstone','Coin']]
MATERIALS=['Stone','Brick','Wood','Metal','Rusted metal','Gold','Leather','Fabric','Glass','Crystal','Skin','Fur','Scales','Grass','Leaves','Soil','Sand','Snow','Ice','Water','Lava']
STYLES=['8-bit retro','16-bit RPG','Detailed 16-bit','Modern pixel art','Top-down RPG','Isometric','Dark fantasy','Medieval fantasy','Science fiction','Cyberpunk','Natural environment']
QUALITY=['Retro','Standard','Detailed','Ultra']
@dataclass
class AdvancedConfig:
 width:int=64; height:int=64; x:int=0; y:int=0; bw:int=64; bh:int=64
 kind:int=0; subtype:int=0; style:int=2; quality:int=2
 structure:int=1; materialSeed:int=1; decor:int=1; detail:int=75; texture:int=65; weather:int=20; outline:int=1
 shadow:int=70; light:int=7; intensity:int=75; ambient:int=40; material:int=0; density:int=65; symmetry:int=1; dither:int=0; transparent:int=1
 background:int=0x182234; edge:int=0x101727; accent:int=0x8665b8; semantic:int=50; lightColor:int=0xffe6bd
 def wire(self):
  d=asdict(self)
  if any(type(v) is not int or not 0<=v<=0xffffffff for v in d.values()):raise ValueError('Unsigned integer parameters required')
  if self.width not in [16,24,32,48,64,96,128,256] or self.height not in [16,24,32,48,64,96,128,256] or not 8<=self.bw<=128 or not 8<=self.bh<=128 or self.x+self.bw>self.width or self.y+self.bh>self.height:raise ValueError('Unsupported image/crop bounds')
  if self.kind not in range(7) or self.subtype not in range(len(SUBTYPES[self.kind])) or self.style not in range(11) or self.quality not in range(4) or self.material not in range(21) or self.light not in range(8):raise ValueError('Unknown renderer preset')
  if any(not 0<=d[k]<=100 for k in ['detail','texture','weather','shadow','intensity','ambient','density','semantic']) or self.outline not in range(3) or any(d[k] not in [0,1] for k in ['symmetry','dither','transparent']) or any(d[k]>0xffffff for k in ['background','edge','accent','lightColor']):raise ValueError('Advanced controls out of range')
  values=list(map(str,d.values()));a=','.join(values[:16]);b=','.join(values[16:]);wire=a+' '+b
  if len(a)>80 or len(b)>129:raise ValueError('Advanced token exceeds existing parser bounds')
  if len(('4294967295 PIX_ADV '+wire).encode())>192:raise ValueError('Parameters exceed existing protocol bound')
  return wire
 def crc(self):return zlib.crc32(struct.pack('<31I',*asdict(self).values()))

def generate(studio,config):
 p=AdvancedConfig(**config) if isinstance(config,dict) else config;p.wire();
 if 'pixelforge11' not in studio.client.handshake.get('capabilities',[]):raise ProtocolError('E_UNAVAILABLE','Requires advanced renderer firmware')
 studio.start('pixelforge');studio.check_cancel()
 result=studio.call('PIX_ADV '+p.wire());rev=result['revision'];start=time.monotonic()
 try:
  while True:
   studio.check_cancel();s=studio.call('PIX_ASTATUS')
   if s['revision']!=rev or s['parameter_crc']!=p.crc():raise ProtocolError('E_STATE','Advanced generation replaced')
   studio.progress({'kind':'pixel','stage':'ESP32 advanced generation','done':s['progress'],'total':100})
   if not s['busy']:break
   if time.monotonic()-start>30:raise ProtocolError('E_TIMEOUT','Advanced crop deadline')
   time.sleep(.015)
  if not s['ready']:raise ProtocolError('E_CANCELLED')
  info=studio.call('PIX_AVIEW');pixels,transfer=studio.asset(info);palette=bytes.fromhex(info['palette'])
  if info['width']!=p.bw or info['height']!=p.bh or info['colors']!=128 or info['revision']!=rev or len(pixels)!=p.bw*p.bh or len(palette)!=384 or any(v>=128 for v in pixels) or zlib.crc32(pixels)!=s['crc']:raise ProtocolError('E_FRAME','Advanced crop validation failed')
  return {'pixels':pixels,'palette':palette,'metadata':{'format':'esp-os-pixelforge-advanced','version':1,'origin':'ESP32','renderer':'PF11-v1','firmware':studio.client.handshake.get('firmware'),'parameters':asdict(p),'device_status':s,'transfer_seconds':transfer,'assembly_seconds':0,'image_sha256':hashlib.sha256(struct.pack('<II',p.bw,p.bh)+pixels+palette).hexdigest(),'palette_sha256':hashlib.sha256(palette).hexdigest(),'sha256':hashlib.sha256(pixels).hexdigest(),'crc32':zlib.crc32(pixels)}}
 except Exception:
  try:studio.call('PIX_CANCEL '+str(rev))
  except Exception:pass
  raise

def assemble(studio,config):
 p=AdvancedConfig(**config) if isinstance(config,dict) else config
 pixels=bytearray(p.width*p.height);rows=[];palette=None;assembly=0.;transfer=0.
 for y in range(0,p.height,128):
  for x in range(0,p.width,128):
   studio.check_cancel();q=replace(p,x=x,y=y,bw=min(128,p.width-x),bh=min(128,p.height-y));f=generate(studio,q)
   if palette is not None and palette!=f['palette']:raise ProtocolError('E_PALETTE','Palette changed between crops')
   palette=f['palette'];t=time.perf_counter()
   for row in range(q.bh):pixels[(y+row)*p.width+x:(y+row)*p.width+x+q.bw]=f['pixels'][row*q.bw:(row+1)*q.bw]
   assembly+=time.perf_counter()-t;transfer+=f['metadata']['transfer_seconds'];rows.append(f['metadata']['device_status'])
 return {'pixels':bytes(pixels),'palette':palette,'metadata':{**f['metadata'],'parameters':asdict(replace(p,x=0,y=0,bw=min(p.width,128),bh=min(p.height,128))),'crop_status':rows,'assembly_seconds':assembly,'transfer_seconds':transfer,'image_sha256':hashlib.sha256(struct.pack('<II',p.width,p.height)+pixels+palette).hexdigest(),'palette_sha256':hashlib.sha256(palette).hexdigest(),'sha256':hashlib.sha256(pixels).hexdigest(),'crc32':zlib.crc32(pixels),'composition':'Windows copies verified ESP32 global-coordinate crops; no host procedural pixels'}}

def image(frame):
 p=frame['metadata']['parameters'];w=p['width'];h=p['height']
 if len(frame['pixels'])!=w*h or len(frame['palette'])!=384 or any(v>=128 for v in frame['pixels']):raise ValueError('Invalid advanced indexed image')
 im=Image.frombytes('P',(w,h),frame['pixels']);im.putpalette(frame['palette']+bytes(384))
 if p['transparent']:im.info['transparency']=0
 return im

def export(frames,path,preset='Generic'):
 if not frames or len(frames)>64:raise ValueError('Select 1–64 frames')
 cols=min(8,len(frames));w=max(f['metadata']['parameters']['width'] for f in frames);h=max(f['metadata']['parameters']['height'] for f in frames)
 sheet=Image.new('RGBA',(cols*w,((len(frames)+cols-1)//cols)*h));entries=[]
 for i,f in enumerate(frames):
  im=image(f).convert('RGBA');x=i%cols*w;y=i//cols*h;sheet.paste(im,(x,y));entries.append({'rect':[x,y,im.width,im.height],'pivot':[im.width/2,im.height],'duration_ms':100,'direction':'front' if f['metadata']['parameters']['kind']==0 else 'none','generation':f['metadata']})
 sheet.save(path)
 palettes={}
 for i,f in enumerate(frames):
  digest=hashlib.sha256(f['palette']).hexdigest();palettes.setdefault(digest,f['palette']);entries[i]['palette_id']=digest
 meta={'format':'esp-os-atlas-v1','preset':preset,'coordinate_system':'top-left, pixels','sprites':entries,'composition':'Host RGBA atlas; each source image uses the ESP32 native128-color palette. Multiple source palettes do not imply a larger embedded palette.'}
 if preset=='Godot':meta['godot_regions']=[{'resource_type':'AtlasTexture','region':e['rect'],'normalized_pivot':[.5,1.0]} for e in entries]
 elif preset=='IsoForge':meta['isoforge_descriptors']=[{'source_rect':e['rect'],'origin':'bottom_center','isometric_tile':frames[i]['metadata']['parameters']['kind']==5,'tile_dimensions':[e['rect'][2],e['rect'][3]]} for i,e in enumerate(entries)]
 meta['adapter_status']='Region/origin descriptors only; engine-native import is not claimed tested'
 for digest,palette in palettes.items():
  file=Path(path).with_name(Path(path).stem+'-'+digest[:12]+'.pal');file.write_text('JASC-PAL\n0100\n128\n'+'\n'.join(' '.join(map(str,palette[i:i+3])) for i in range(0,384,3))+'\n')
  for e in entries:
   if e['palette_id']==digest:e['palette_file']=file.name
 Path(path).with_suffix('.json').write_text(json.dumps(meta,indent=2))
 Path(path).with_suffix('.pal').write_text('JASC-PAL\n0100\n128\n'+'\n'.join(' '.join(map(str,frames[0]['palette'][i:i+3])) for i in range(0,384,3))+'\n')

def dispatch(studio,operation,args):
 if operation=='advanced_generate':return assemble(studio,args['config'])
 if operation=='advanced_batch':
  p=AdvancedConfig(**args['config']);count=args.get('count',4)
  if type(count) is not int or not 1<=count<=16:raise ValueError('Related batch limit16')
  return [assemble(studio,replace(p,decor=(p.decor+i)&0xffffffff)) for i in range(count)]
 if operation=='advanced_save':
  from .filevault import FileVault
  p=AdvancedConfig(**args['config']);f=assemble(studio,p)
  if f['metadata']['sha256']!=args['sha256'] or args.get('image_sha256',f['metadata']['image_sha256'])!=f['metadata']['image_sha256']:raise ProtocolError('E_HASH','Cannot reproduce selected image')
  studio.start('filevault')
  with tempfile.TemporaryDirectory(prefix='esp-os-pf11-') as folder:
   path=Path(folder)/'image.png';image(f).save(path);return FileVault(studio.client,studio.cancel,studio.progress).upload(path,args['path'],args.get('replace',False))
 raise ProtocolError('E_COMMAND')
