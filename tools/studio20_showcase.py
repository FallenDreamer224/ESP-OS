"""Actual current ESP32 quality/material examples plus clearly attributed preserved physical assets."""
from pathlib import Path
from dataclasses import replace
import sys,json
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from desktop.protocol import Client,SerialTransport
from desktop.studio import Studio
from desktop.advanced import AdvancedConfig,assemble,image,export
from desktop.pixel_quality import analyze_frame
D=R/'data/phase20';out=D/'showcase.json';assert not out.exists();folder=D/'gallery/showcase';folder.mkdir(parents=True,exist_ok=False);record={'role':__doc__,'images':[],'fallback_probes':[]};c=Client(SerialTransport());c.hello();s=Studio(c);record['hello']=c.handshake;record['tested_components']=json.loads((R/'builds/studio20/candidate3/manifest.json').read_text(encoding='utf-8'))
def save():out.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
def capture(name,p):
 f=assemble(s,p);image(f).save(folder/(name+'.png'));metadata={'name':name,**f['metadata'],'diagnostics':analyze_frame(f)};(folder/(name+'.json')).write_text(json.dumps(metadata,indent=2),encoding='utf-8');record['images'].append(metadata);save();return f
try:
 for kind,sub in [(7,0),(7,1),(9,0),(8,2)]:
  for q in [1,2]:capture(f'compare-{kind}-{sub}-q{q}',AdvancedConfig(kind=kind,subtype=sub,quality=q,detail=90,structure=17,decor=17,materialSeed=17,semantic=0,material=3 if kind==7 and sub==1 else 2 if kind==8 else 0))
 for name,p in [('moss-cottage',AdvancedConfig(kind=7,semantic=0,quality=3,style=10,weather=80)),('corroded-crate',AdvancedConfig(kind=8,semantic=0,quality=3,material=3,weather=85)),('clean-metal-crate',AdvancedConfig(kind=8,semantic=0,quality=3,material=3,weather=0)),('blue-cloth-table',AdvancedConfig(kind=8,subtype=2,semantic=0,quality=3,material=2,accent=0x426c96))]:capture(name,p)
 for material in [11,7,12,19]:
  f=assemble(s,AdvancedConfig(kind=4,material=material,quality=3,width=32,height=32,bw=32,bh=32,detail=100,texture=100,dither=1));record['fallback_probes'].append(f['metadata']);save()
  if f['metadata']['encodings']==['raw8']:record['physical_raw_fallback_observed']=True;break
 record['physical_raw_fallback_observed']=record.get('physical_raw_fallback_observed',False)
finally:
 try:s.call('STOP pixelforge')
 except Exception:pass
 c.close();save()
def frame(path):
 m=json.loads(path.with_suffix('.json').read_text(encoding='utf-8'));im=Image.open(path);return {'pixels':im.tobytes(),'palette':bytes(im.getpalette()[:384]),'metadata':m}
def old(name):return frame(R/'data/phase11/gallery/final'/(name+'-3.png'))
def new(kind,sub):return frame(D/'gallery/final'/f'{kind}-{sub}-seed17.png')
packs={'Medieval-Fantasy':[new(9,0),new(7,0),new(8,2),new(8,1),old('elf-mage'),old('sword'),old('shield'),old('potion'),old('tree'),old('stone')],
 'Sci-Fi-Space':[new(9,1),new(7,1),new(7,2),new(8,3),old('metal'),frame(folder/'clean-metal-crate.png')],
 'Natural-Environment':[old('tree'),old('rock'),old('terrain-grass'),old('stone'),old('wood'),old('water'),frame(folder/'moss-cottage.png')]}
root=D/'showcases';root.mkdir(exist_ok=False)
for name,frames in packs.items():
 target=root/name;target.mkdir();export(frames,target/'atlas.png','Generic')
 for i,f in enumerate(frames):image(f).save(target/(str(i)+'.png'))
 (target/'README.md').write_text('Actual ESP32 source assets. New PF20 images use candidate3; preserved PF11 examples retain their original firmware metadata. These are coordinated example collections, not generated worlds or engine-native projects. Source palettes are recorded individually; no claim of one identical palette across all renderer families.\n',encoding='utf-8')
sheet=Image.new('RGB',(5*220,4*230),(18,25,39));draw=ImageDraw.Draw(sheet)
for row,(kind,sub,legacy,prior,title) in enumerate([(9,0,0,'warrior','Knight'),(7,0,8,'medieval-house','Cottage'),(7,1,None,'sci-fi-facility','Habitat'),(8,2,None,None,'Writing table')]):
 images=[]
 if legacy is None:images.append((None,'Legacy: no equivalent'))
 else:images.append((Image.open(R/'data/phase11/gallery/legacy'/f'{legacy}.png').convert('RGBA'),'Legacy32 · approximate type'))
 images.append((image(old(prior)).convert('RGBA') if prior else None,'PF11 Ultra64 · prior recipe' if prior else 'PF11: no equivalent'))
 for q in [1,2]:images.append((Image.open(folder/f'compare-{kind}-{sub}-q{q}.png').convert('RGBA'),['','Standard64','Detailed64'][q]))
 images.append((image(new(kind,sub)).convert('RGBA'),'PF20 Ultra64'))
 for col,(im,label) in enumerate(images):
  x=col*220;y=row*230;draw.text((x+4,y+4),title+' / '+label,fill='white')
  if im is not None:im=im.resize((192,192),Image.Resampling.NEAREST);sheet.paste(im,(x+10,y+29),im)
sheet.save(D/'gallery/before-after.png');print('Actual examples, physical fallback:',record['physical_raw_fallback_observed'])
