from pathlib import Path
import sys,json
from dataclasses import replace
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from desktop.protocol import Client,SerialTransport
from desktop.studio import Studio
from desktop.advanced import AdvancedConfig,assemble,image,SUBTYPES
out=R/'data/phase11/extra-visual.json';assert not out.exists();folder=R/'data/phase11/gallery/extra';folder.mkdir()
c=Client(SerialTransport());c.hello();s=Studio(c);rows=[]
try:
 sheet=Image.new('RGB',(768,4*220),(24,33,48));draw=ImageDraw.Draw(sheet)
 for row,(kind,sub,old,name) in enumerate([(0,0,0,'Warrior'),(0,4,2,'Robot'),(1,0,7,'Sword'),(4,0,13,'Water')]):
  oldim=Image.open(R/'data/phase11/gallery/legacy'/(str(old)+'.png')).convert('RGBA');im=oldim.resize((160,160),Image.Resampling.NEAREST);sheet.paste(im,(16,row*220+30),im);draw.text((12,row*220+8),name+' Legacy'+str(old)+' 32px',fill='white')
  for col,q in enumerate([1,2,3],1):
   f=assemble(s,AdvancedConfig(kind=kind,subtype=sub,width=32,height=32,bw=32,bh=32,quality=q,structure=17,materialSeed=17,decor=17,material=19 if kind==4 else 0));im=image(f);im.save(folder/(name+'32-q'+str(q)+'.png'));rows.append({'label':name+'32-q'+str(q),**f['metadata']});im=im.convert('RGBA').resize((160,160),Image.Resampling.NEAREST);sheet.paste(im,(col*192+16,row*220+30),im);draw.text((col*192+12,row*220+8),['','Standard32','Detailed32','Ultra32'][col],fill='white')
 sheet.save(R/'data/phase11/gallery/comparison32.png')
 thumbs=[]
 for kind in [0,1,2,3,6]:
  for sub,name in enumerate(SUBTYPES[kind]):
   f=assemble(s,AdvancedConfig(kind=kind,subtype=sub,quality=3));image(f).save(folder/(str(kind)+'-'+str(sub)+'.png'));rows.append({'label':name,**f['metadata']});thumbs.append((name,image(f).convert('RGBA')))
 contact=Image.new('RGB',(6*180,((len(thumbs)+5)//6)*190),(24,33,48));draw=ImageDraw.Draw(contact)
 for i,(name,im) in enumerate(thumbs):
  x=i%6*180;y=i//6*190;draw.text((x+5,y+3),name,fill='white');p=im.resize((160,160),Image.Resampling.NEAREST);contact.paste(p,(x+8,y+22),p)
 contact.save(R/'data/phase11/gallery/subtypes.png');out.write_text(json.dumps({'firmware':c.handshake['firmware'],'binaries':json.loads((R/'builds/core/sha256.json').read_text()),'images':rows},indent=2)+'\n')
finally:s.call('STOP pixelforge');c.close()
print('Extra actual images',len(rows))
