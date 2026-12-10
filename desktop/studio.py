"""Clients for ESP32 creative engines; this module never simulates or generates art."""
from dataclasses import asdict,dataclass
import base64
import hashlib
import json
from pathlib import Path
import struct
import time
import zlib
from PIL import Image
from .filevault import remote_path
from .protocol import ProtocolError

CATEGORIES=[
    'Characters / Humanoid','Characters / Monster','Characters / Robot','Characters / Alien','Characters / Decorative NPC',
    'Items / Potion','Items / Crystal','Items / Tool','Items / Container','Items / Relic',
    'Terrain / Grass','Terrain / Stone','Terrain / Sand','Terrain / Water','Terrain / Snow','Terrain / Lunar','Terrain / Alien',
    'Space / Planet','Space / Moon','Space / Asteroid','Space / Star','Space / Spaceship','Space / Nebula',
    'Maps / Dungeon','Maps / Island','Maps / Cave','Maps / Heightmap','Maps / Biomes',
    'Abstract / Mandelbrot','Abstract / Geometry','Abstract / Symmetrical','Abstract / Noise','Abstract / Voronoi',
]
ENVIRONMENTS=['Uniform','Clusters','Islands','Desert','Forest','Hazard zones','Randomized']
SIZES=[8,16,24,32,48,64,96,128]
PALETTE_NAMES=['Forest','Cosmic','Retro','Monochrome','Candy','Earth']

@dataclass
class BioConfig:
    width:int=32
    capacity:int=128
    initial:int=32
    seed:int=1
    environment:int=0
    mutation:int=60
    regeneration:int=8
    food:int=8
    hazards:int=4
    rate:int=20
    def wire(self):
        values=asdict(self)
        if any(type(v) is not int for v in values.values()):raise ValueError('BioSim parameters must be integers')
        if self.width not in [16,32,64,96,128] or not 16<=self.capacity<=min(1024,self.width**2) or not 0<=self.initial<=self.capacity or not 0<=self.seed<=0xffffffff or not 0<=self.environment<7 or not 0<=self.mutation<=1000 or not 0<=self.regeneration<=64 or not 0<=self.food<=15 or not 0<=self.hazards<=100 or not 1<=self.rate<=200:raise ValueError('BioSim parameters exceed device limits')
        return ','.join(str(v) for v in values.values())

@dataclass
class PixelConfig:
    category:int=0
    width:int=32
    seed:int=1
    colors:int=16
    preset:int=1
    symmetry:int=1
    noise:int=30
    variation:int=50
    outline:int=1
    shading:int=65
    density:int=50
    complexity:int=4
    detail:int=5
    transparent:int=1
    def wire(self):
        values=asdict(self)
        if any(type(v) is not int for v in values.values()):raise ValueError('PixelForge parameters must be integers')
        if not 0<=self.category<len(CATEGORIES) or self.width not in SIZES or not 0<=self.seed<=0xffffffff or not 2<=self.colors<=16 or not 0<=self.preset<6 or self.symmetry not in range(4) or self.outline not in [0,1] or self.transparent not in [0,1] or any(not 0<=v<=100 for v in [self.noise,self.variation,self.shading,self.density]) or not 1<=self.complexity<=16 or not 0<=self.detail<=16:raise ValueError('PixelForge parameters exceed device limits')
        return ','.join(str(v) for v in values.values())

class Studio:
    def __init__(self,client,cancel=None,progress=None):
        self.client=client;self.cancel=cancel or (lambda:False);self.progress=progress or (lambda d:None)
        self.bio_grid=None;self.bio_revision='-';self.last_bio=None
    def call(self,command):
        r=self.client.request(command)
        if not r['ok']:
            reason=r['data'].get('reason','') if isinstance(r.get('data'),dict) else ''
            reason={'heap_or_contiguous_margin_reduce_workload':'Not enough safe memory; reduce world/population or stop another app.','heap_or_contiguous_margin_reduce_image':'Not enough safe memory; reduce image size or stop another app.'}.get(reason,reason)
            raise ProtocolError(r['code'],reason or command.split()[0])
        return r['data']
    def start(self,name):
        r=self.client.request('START '+name)
        if r['code'] not in ['OK','E_STATE']:raise ProtocolError(r['code'],f'Cannot start {name}; reduce other workloads or leave safe mode')
    def check_cancel(self):
        if self.cancel():raise ProtocolError('E_CANCELLED','Creative operation cancelled')
    def asset(self,info):
        if type(info.get('size')) is not int or not 0<info['size']<=32768 or not 1<=info.get('chunk',0)<=1536:raise ProtocolError('E_FRAME','Invalid device view bounds')
        tid=info['id'];data=bytearray();started=time.monotonic()
        try:
            while len(data)<info['size']:
                self.check_cancel();length=min(info['chunk'],info['size']-len(data));r=self.call(f'ASSET_READ {tid}:{len(data)} {length}')
                try:block=base64.b64decode(r['b64'],validate=True)
                except (ValueError,KeyError) as exc:raise ProtocolError('E_FRAME','Invalid base64 snapshot') from exc
                if r['id']!=tid or r['offset']!=len(data) or r['length']!=length or len(block)!=length or zlib.crc32(block)!=r['crc']:raise ProtocolError('E_CRC','Snapshot chunk mismatch')
                data.extend(block);self.progress({'kind':info['kind'],'stage':'transfer','done':len(data),'total':info['size']})
            self.check_cancel()
            if zlib.crc32(data)!=info['crc']:raise ProtocolError('E_CRC','Snapshot content mismatch')
            self.call(f"ASSET_END {tid} {info['crc']}");tid=None
            return bytes(data),time.monotonic()-started
        finally:
            if tid is not None:
                try:self.call(f'ASSET_CANCEL {tid}')
                except Exception:pass
    def bio_new(self,config,neural=False):
        if isinstance(config,dict):config=BioConfig(**config)
        self.start('biosim');self.call('BIO_NEW '+config.wire()+(' NEURAL' if neural else ''))
        self.bio_grid=None;self.bio_revision='-';return self.bio_frame()
    def bio_frame(self):
        stats=self.call('BIO_STATUS');info=self.call('BIO_VIEW '+self.bio_revision)
        if info.get('unchanged'):
            if 'epoch' in info:self.bio_revision=f"{info['epoch']}:{info['tick']}"
            return {'stats':stats,'view':self.last_bio,'unchanged':True}
        raw,seconds=self.asset(info);w=info['width'];grid_bytes=info['grid_bytes'];population=info['population']
        if w not in [16,32,64,96,128] or not 0<=population<=1024 or len(raw)!=grid_bytes+population*12:raise ProtocolError('E_FRAME','BioSim view layout mismatch')
        if info['mode']=='full':
            if grid_bytes!=w*w:raise ProtocolError('E_FRAME','Full grid length mismatch')
            grid=bytearray(raw[:grid_bytes])
        elif info['mode']=='delta':
            if self.bio_grid is None or len(self.bio_grid)!=w*w or grid_bytes!=info['records']*3:raise ProtocolError('E_FRAME','Delta baseline mismatch')
            grid=bytearray(self.bio_grid)
            for cell,value in struct.iter_unpack('<HB',raw[:grid_bytes]):
                if cell>=w*w:raise ProtocolError('E_FRAME','Delta cell exceeds world')
                grid[cell]=value
        else:raise ProtocolError('E_FRAME','Unknown BioSim snapshot mode')
        organisms=[];seen=set();ids=set()
        for oid,lineage,cell,energy in struct.iter_unpack('<IIHH',raw[grid_bytes:]):
            if cell>=w*w or cell in seen or oid in ids or not oid or energy>1023:raise ProtocolError('E_FRAME','Invalid organism snapshot')
            seen.add(cell);ids.add(oid);organisms.append({'id':oid,'lineage':lineage,'cell':cell,'energy':energy,'x':cell%w,'y':cell//w})
        if any(v>>4>3 for v in grid):raise ProtocolError('E_FRAME','Unknown terrain')
        self.bio_grid=grid;self.bio_revision=f"{info['epoch']}:{info['tick']}"
        view={'metadata':info,'grid':bytes(grid),'organisms':organisms,'transfer_seconds':seconds,'transfer_bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
        self.last_bio=view;return {'stats':stats,'view':view,'unchanged':False}
    def bio_control(self,action,value=None):
        commands={'run':f'BIO_RUN {value}','pause':'BIO_PAUSE','step':f'BIO_STEP {value or 1}','reset':'BIO_RESET','cancel':'BIO_CANCEL'}
        self.call(commands[action]);return self.bio_frame()
    def bio_save(self,path,kind='state',replace=False):
        self.start('filevault');self.call(f"BIO_SAVE {remote_path(path)} {kind+(':replace' if replace else '')}");return {'path':path,'stats':self.call('BIO_STATUS')}
    def bio_load(self,path):
        self.start('biosim');self.start('filevault');self.call('BIO_LOAD '+remote_path(path));self.bio_grid=None;self.bio_revision='-';return self.bio_frame()
    def pixel_generate(self,config,custom_palette=None):
        if isinstance(config,dict):config=PixelConfig(**config)
        custom_palette=custom_palette or '-'
        if custom_palette!='-' and (len(custom_palette)!=config.colors*6 or any(c not in '0123456789abcdefABCDEF' for c in custom_palette)):raise ProtocolError('E_PALETTE','Custom palette must provide one RRGGBB color per index')
        self.start('pixelforge');self.check_cancel();accepted=self.call('PIX_GEN '+config.wire()+' '+custom_palette);revision=accepted.get('revision');started=time.monotonic()
        try:
            while True:
                self.check_cancel();status=self.call('PIX_STATUS');self.progress({'kind':'pixel','stage':'generation','done':status['progress'],'total':100})
                if revision is None:revision=status['revision']
                if status['revision']!=revision or any(status.get(k)!=v for k,v in asdict(config).items()):raise ProtocolError('E_STATE','Generation changed on another connection; retry')
                if not status['busy']:break
                if time.monotonic()-started>30:raise ProtocolError('E_TIMEOUT','PixelForge generation exceeded 30 seconds')
                time.sleep(.025)
            if not status['ready']:raise ProtocolError('E_CANCELLED','Device generation cancelled')
            info=self.call('PIX_VIEW');pixels,seconds=self.asset(info)
            if len(pixels)!=config.width**2 or any(v>=config.colors for v in pixels) or info['width']!=config.width or info['colors']!=config.colors or info['revision']!=revision or bool(info['transparent'])!=bool(config.transparent) or zlib.crc32(pixels)!=status['crc']:raise ProtocolError('E_FRAME','Indexed image layout mismatch')
            palette=bytes.fromhex(info['palette'])
            if len(palette)!=config.colors*3 or palette.hex()!=status['palette'] or (custom_palette!='-' and palette!=bytes.fromhex(custom_palette)):raise ProtocolError('E_PALETTE','Palette mismatch')
            return {'pixels':pixels,'palette':palette,'metadata':{'format':'esp-os-pixelforge','version':1,'origin':'ESP32','device':self.client.handshake.get('device'),'firmware':self.client.handshake.get('firmware'),'parameters':asdict(config),'custom_palette':custom_palette,'device_status':status,'transfer_seconds':seconds,'transfer_bytes':len(pixels),'sha256':hashlib.sha256(pixels).hexdigest(),'crc32':zlib.crc32(pixels)}}
        except Exception:
            try:self.call('PIX_CANCEL'+(' '+str(revision) if revision is not None else ''))
            except Exception:pass
            raise
    def pixel_save(self,path,config=None,custom_palette=None,expected_sha=None,replace=False):
        if config is not None:
            frame=self.pixel_generate(config,custom_palette)
            if expected_sha and frame['metadata']['sha256']!=expected_sha:raise ProtocolError('E_HASH','Selected image could not be reproduced on this firmware')
        self.start('filevault');self.call('PIX_SAVE '+remote_path(path)+(' CONFIRM' if replace else ''));return {'path':path,'status':self.call('PIX_STATUS')}

def indexed_image(frame):
    """Encode/export device pixels; no artwork algorithm runs on the host."""
    p=frame['metadata']['parameters'];w=p['width'];pixels=frame['pixels'];palette=frame['palette']
    if w not in SIZES or len(pixels)!=w*w or len(palette)!=p['colors']*3 or any(v>=p['colors'] for v in pixels):raise ValueError('Invalid indexed frame')
    image=Image.frombytes('P',(w,w),pixels);image.putpalette(list(palette)+[0]*(768-len(palette)))
    if p['transparent']:image.info['transparency']=0
    return image

def export_image(frame,destination):
    destination=Path(destination);indexed_image(frame).save(destination,format='PNG')
    destination.with_suffix('.json').write_text(json.dumps(frame['metadata'],indent=2),encoding='utf-8')

def export_sheet(frames,destination,columns=8):
    if not frames or len(frames)>100:raise ValueError('Select 1-100 device images')
    tile=max(f['metadata']['parameters']['width'] for f in frames);columns=max(1,min(columns,len(frames)));rows=(len(frames)+columns-1)//columns
    sheet=Image.new('RGBA',(tile*columns,tile*rows),(0,0,0,0));metadata=[]
    for i,frame in enumerate(frames):
        im=indexed_image(frame).convert('RGBA');x=i%columns*tile;y=i//columns*tile;sheet.paste(im,(x,y));metadata.append({'x':x,'y':y,'width':im.width,'height':im.height,**frame['metadata']})
    sheet.save(destination,format='PNG');Path(destination).with_suffix('.json').write_text(json.dumps({'format':'esp-os-sprite-sheet','tile':tile,'images':metadata},indent=2),encoding='utf-8')

def dispatch_studio(studio,operation,args,emit_item=None):
    if operation.startswith('advanced_'):
        from .advanced import dispatch
        return dispatch(studio,operation,args)
    if operation=='image_call':return studio.client.request(args['command'])
    if operation.startswith('neural_'):
        from .neural_client import dispatch_neural
        return dispatch_neural(studio,operation,args)
    if operation=='bio_new':return studio.bio_new(args['config'],args.get('neural',False))
    if operation=='bio_frame':return studio.bio_frame()
    if operation=='bio_control':return studio.bio_control(**args)
    if operation=='bio_genome':return studio.call('BIO_GENOME '+str(args['id']))
    if operation=='bio_inspect':return studio.call('BIO_INSPECT '+str(args['id']))
    if operation=='bio_save':return studio.bio_save(**args)
    if operation=='bio_load':return studio.bio_load(**args)
    if operation=='pixel_generate':return studio.pixel_generate(**args)
    if operation=='pixel_save':return studio.pixel_save(**args)
    if operation=='pixel_batch':
        count=args['count']
        if type(count) is not int or not 1<=count<=100:raise ValueError('Batch limit is 100 images')
        records=[]
        for i in range(count):
            studio.check_cancel();config={**args['config'],'seed':(args['config']['seed']+i)&0xffffffff}
            if args.get('cycle_categories'):config['category']=(config['category']+i)%len(CATEGORIES)
            if args.get('cycle_sizes'):config['width']=SIZES[i%len(SIZES)]
            frame=studio.pixel_generate(config,args.get('custom_palette'))
            if emit_item:emit_item(frame)
            records.append(frame['metadata']);studio.progress({'kind':'batch','stage':'generation','done':i+1,'total':count})
        return {'images':records}
    raise ProtocolError('E_COMMAND',operation)
