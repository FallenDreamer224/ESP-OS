"""Actual ESP32 gallery; Pillow lays out already generated pixels only."""
from pathlib import Path
import sys,json,time
from dataclasses import replace,asdict
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from desktop.protocol import Client,SerialTransport
from desktop.studio import Studio,PixelConfig
from desktop.advanced import AdvancedConfig,assemble,image
label=sys.argv[1];assert label.isalnum();out=R/'data/phase11'/('gallery-'+label+'.json');assert not out.exists();folder=R/'data/phase11/gallery'/label;folder.mkdir(parents=True)
c=Client(SerialTransport());c.hello();s=Studio(c);records=[]
cases=[('warrior',0,0,0),('elf-mage',0,1,0),('robot',0,4,2),('sword',1,0,7),('shield',1,3,8),('medieval-house',2,0,8),('sci-fi-facility',2,1,8),('tree',3,0,10),('rock',3,2,11),('terrain-grass',4,0,10),('isometric-house',2,2,8),('stone',4,0,11),('wood',4,0,11),('metal',4,0,11),('water',4,0,13),('potion',6,0,5),('isometric-tile',5,0,10)]
sheet=Image.new('RGB',(4*224,len(cases)*194),(21,29,43));draw=ImageDraw.Draw(sheet)
try:
 for row,(name,kind,sub,legacy) in enumerate(cases):
  old=Image.open(R/'data/phase11/gallery/legacy'/(str(legacy)+'.png')).convert('RGBA');sheet.paste(old.resize((160,160),Image.Resampling.NEAREST),(15,row*194+25),old.resize((160,160),Image.Resampling.NEAREST))
  draw.text((12,row*194+5),name+' / Legacy32',fill='white')
  material={'stone':0,'wood':2,'metal':3,'water':19,'terrain-grass':13,'isometric-tile':13}.get(name,0)
  for col,q in enumerate([1,2,3],1):
   p=AdvancedConfig(kind=kind,subtype=sub,quality=q,structure=17,materialSeed=17,decor=17,material=material,style=8 if name in ['robot','sci-fi-facility'] else 2,height=32 if kind==5 else 64,bh=32 if kind==5 else 64)
   f=assemble(s,p);im=image(f);im.save(folder/(name+'-'+str(q)+'.png'));(folder/(name+'-'+str(q)+'.json')).write_text(json.dumps(f['metadata'],indent=2));records.append({'name':name,'quality':q,**f['metadata']})
   preview=im.convert('RGBA').resize((192,96 if kind==5 else 160),Image.Resampling.NEAREST);sheet.paste(preview,(col*224+8,row*194+25),preview);draw.text((col*224+8,row*194+5),['','Standard','Detailed','Ultra'][col]+' native64',fill='white')
  sheet.save(R/'data/phase11/gallery'/('comparison-'+label+'.png'));out.write_text(json.dumps({'role':__doc__,'firmware':c.handshake['firmware'],'binaries':json.loads((R/'builds/core/sha256.json').read_text()),'images':records},indent=2))
finally:
 try:s.call('STOP pixelforge')
 finally:c.close()
print('Actual device gallery images',len(records))
