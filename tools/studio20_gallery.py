"""Actual ESP32 Studio20 visual candidates; Pillow only arranges verified device pixels."""
from pathlib import Path
from dataclasses import replace,asdict
import sys,json,time,hashlib
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from desktop.protocol import Client,SerialTransport
from desktop.studio import Studio
from desktop.advanced import AdvancedConfig,assemble,image,SUBTYPES
from desktop.pixel_quality import analyze_frame
label=sys.argv[1];assert label.isalnum();D=R/'data/phase20';out=D/('gallery-'+label+'.json');assert not out.exists();folder=D/'gallery'/label;folder.mkdir(parents=True,exist_ok=False)
c=Client(SerialTransport());c.hello();s=Studio(c);record={'role':__doc__,'firmware':c.handshake,'images':[],'status':'running','tested_components':json.loads((R/'builds/studio20'/(sys.argv[2] if len(sys.argv)>2 else label)/'manifest.json').read_text(encoding='utf-8'))};pictures=[]
def save():out.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
try:
 record['initial']=s.call('STATUS');save()
 for kind,subtypes in [(7,range(3)),(8,range(4)),(9,range(2))]:
  for subtype in subtypes:
   for seed in [1,17,903]:
    p=AdvancedConfig(kind=kind,subtype=subtype,quality=3,detail=90,semantic=0,structure=seed,decor=seed,materialSeed=seed,material=3 if (kind==7 and subtype==1 or kind==8 and subtype==3) else 2 if kind==8 else 0)
    started=time.perf_counter();f=assemble(s,p);seconds=time.perf_counter()-started
    name=f'{kind}-{subtype}-seed{seed}';im=image(f);im.save(folder/(name+'.png'));metadata={**f['metadata'],'name':name,'title':SUBTYPES[kind][subtype],'wall_seconds':seconds,'diagnostics':analyze_frame(f)};(folder/(name+'.json')).write_text(json.dumps(metadata,indent=2),encoding='utf-8');record['images'].append(metadata);pictures.append((SUBTYPES[kind][subtype]+f' · seed{seed}',im.copy()));save();print(name,round(seconds,3),f['metadata']['device_status']['stack'],flush=True)
 # Scale+quality comparisons use identical seeds and palette settings.
 for kind,subtype in [(7,0),(7,1),(9,0),(8,2)]:
  for seed in [1,17,903]:
   for q in [1,2,3]:
    p=AdvancedConfig(kind=kind,subtype=subtype,width=32,height=32,bw=32,bh=32,quality=q,detail=90,semantic=0,structure=seed,decor=seed,materialSeed=seed,material=3 if kind==7 and subtype==1 else 2 if kind==8 else 0)
    f=assemble(s,p);name=f'{kind}-{subtype}-32-seed{seed}-q{q}';im=image(f);im.save(folder/(name+'.png'));metadata={'name':name,**f['metadata'],'diagnostics':analyze_frame(f)};(folder/(name+'.json')).write_text(json.dumps(metadata,indent=2),encoding='utf-8');record['images'].append(metadata);save()
 record['final']=s.call('STATUS');record['status']='captured; pending visual review'
except Exception as e:record['status']='failed';record['error']=str(e);raise
finally:
 try:s.call('STOP pixelforge')
 except Exception:pass
 c.close();save()
sheet=Image.new('RGB',(3*230,9*224),(18,25,39));draw=ImageDraw.Draw(sheet)
for i,(title,im) in enumerate(pictures):
 x=i%3*230;y=i//3*224;draw.text((x+5,y+5),title,fill='white');scaled=im.convert('RGBA').resize((192,192),Image.Resampling.NEAREST);sheet.paste(scaled,(x+12,y+25),scaled)
sheet.save(folder.parent/('contact-'+label+'.png'))
print('Captured',len(record['images']),'actual device frames')
