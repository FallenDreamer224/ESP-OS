"""Actual exposed Studio20 projection/Retro checks; no firmware or data writes."""
from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from desktop.protocol import Client,SerialTransport
from desktop.studio import Studio
from desktop.advanced import AdvancedConfig,assemble,image
D=R/'data/phase20';out=D/'exposed-modes.json';assert not out.exists();folder=D/'gallery/exposed-modes';folder.mkdir(parents=True,exist_ok=False);record={'role':__doc__,'tests':[],'images':[]};c=Client(SerialTransport());c.hello();s=Studio(c);record['hello']=c.handshake;record['tested_components']=json.loads((R/'builds/core/sha256.json').read_text(encoding='utf-8'))
def save():out.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
try:
 for mode in ['top','retro']:
  for kind,count in [(7,3),(8,4),(9,2)]:
   if mode=='top' and kind==9:continue
   for sub in range(count):
    p=AdvancedConfig(kind=kind,subtype=sub,style=4 if mode=='top' else 0,quality=3 if mode=='top' else 0,semantic=0,material=3 if kind==7 and sub==1 or kind==8 and sub==3 else 2 if kind==8 else 0)
    f=assemble(s,p);name=f'{mode}-{kind}-{sub}';image(f).save(folder/(name+'.png'));record['images'].append({'name':name,**f['metadata']});ok=len(f['pixels'])==4096 and any(f['pixels']) and max(f['pixels'])<128;record['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save();assert ok
 record['final']=s.call('STATUS')
except Exception as error:record['error']=str(error);save();raise
finally:
 try:s.call('STOP pixelforge')
 except Exception:pass
 c.close();save()
print('Actual exposed mode checks:',len(record['tests']))
