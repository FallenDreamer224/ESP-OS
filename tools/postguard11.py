"""Focused final-binary checks after format guard/catalog curation only."""
from pathlib import Path
import sys,json,time
from dataclasses import replace
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from desktop.protocol import Client,SerialTransport
from desktop.studio import Studio,PixelConfig
from desktop.advanced import AdvancedConfig,assemble,image
out=R/'data/phase11/final-binary.json';assert not out.exists();c=Client(SerialTransport());c.hello();s=Studio(c);tests=[]
def check(name,ok):tests.append({'name':name,'status':'passed' if ok else 'failed'});assert ok,name
try:
 prior=json.loads((R/'data/phase11/gallery-final.json').read_text());lookup={(x['name'],x['quality']):x for x in prior['images']}
 cases=[('warrior',0,0,0),('elf-mage',0,1,0),('robot',0,4,0),('sword',1,0,0),('shield',1,3,0),('medieval-house',2,0,0),('sci-fi-facility',2,1,0),('tree',3,0,0),('rock',3,2,0),('isometric-house',2,2,0),('stone',4,0,0),('wood',4,0,2),('metal',4,0,3),('water',4,0,19),('potion',6,0,0)]
 for name,kind,sub,m in cases:
  p=AdvancedConfig(kind=kind,subtype=sub,quality=3,structure=17,materialSeed=17,decor=17,material=m,style=8 if name in ['robot','sci-fi-facility'] else 2);f=assemble(s,p);check('retained_gallery_exact_'+name,f['metadata']['sha256']==lookup[name,3]['sha256'])
 check('legacy_status_refuses_advanced_palette',c.request('PIX_STATUS')['code']=='E_STATE');check('legacy_view_refuses_advanced_frame',c.request('PIX_VIEW')['code']=='E_STATE');check('legacy_save_refuses_advanced_format',c.request('PIX_SAVE /not-created.pxi')['code']=='E_STATE');check('still_healthy_after_format_rejection',s.call('STATUS')['heap_integrity'])
 for invalid in [(0,8),(2,3)]:
  p=AdvancedConfig(kind=invalid[0],subtype=invalid[1]);from dataclasses import asdict;fields=list(asdict(p).values());wire=','.join(map(str,fields[:16]))+' '+','.join(map(str,fields[16:]));check('unfinished_subtype_rejected_'+str(invalid),c.request('PIX_ADV '+wire)['code']=='E_VALUE')
 baseline=json.loads((R/'data/phase11/baseline.json').read_text())
 for e in baseline['legacy']:
  f=s.pixel_generate(PixelConfig(category=e['kind'],width=32,seed=17));check('final_legacy_'+str(e['kind']),f['metadata']['sha256']==e['sha256'])
finally:
 s.call('STOP pixelforge');status=s.call('STATUS');c.close();out.write_text(json.dumps({'role':__doc__,'binaries':json.loads((R/'builds/core/sha256.json').read_text()),'tests':tests,'final':status,'earlier_full_suite':'validation-technical.json; unchanged retained renderer output confirmed here'},indent=2)+'\n')
print('Final binary checks',len(tests))
