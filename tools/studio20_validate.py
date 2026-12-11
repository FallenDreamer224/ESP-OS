"""Focused physical Studio20 acceptance. Never uses simulated rendering results."""
from pathlib import Path
from dataclasses import asdict,replace
import sys,json,time,zlib,secrets,hashlib
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from desktop.protocol import Client,SerialTransport
from desktop.studio import Studio,PixelConfig,BioConfig
from desktop.advanced import AdvancedConfig,generate,assemble,image,dispatch
from desktop.filevault import FileVault
from desktop.pixel_descriptors import AssetDescriptor,evolve,interpret_prompt
label=sys.argv[1];assert label.isalnum();D=R/'data/phase20';out=D/('technical-'+label+'.json');assert not out.exists();folder=D/'gallery'/('technical-'+label);folder.mkdir(parents=True,exist_ok=False)
previous=json.loads((D/('technical-'+sys.argv[2]+'.json')).read_text(encoding='utf-8')) if len(sys.argv)>2 and sys.argv[2].isalnum() else None
class CountingSerial(SerialTransport):
 def __init__(self):super().__init__();self.rx=0;self.tx=0;self.requests=0
 def read(self):
  data=super().read();self.rx+=len(data);return data
 def write(self,data):self.tx+=len(data);self.requests+=1;super().write(data)
c=Client(CountingSerial());c.hello();s=Studio(c);record={'role':__doc__,'hello':c.handshake,'tests':[],'samples':[],'benchmarks':[],'tested_components':json.loads((R/'builds/core/sha256.json').read_text(encoding='utf-8'))};owned=[];paths=[]
def save():out.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
def check(name,ok):record['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save();assert ok,name
def render(p,name=None,compact=True):
 t=time.perf_counter();f=assemble(s,p,compressed=compact);row={'label':name,'wall_seconds':time.perf_counter()-t,**f['metadata']};record['samples'].append(row)
 if name:image(f).save(folder/(name+'.png'))
 save();return f
try:
 record['initial']=s.call('STATUS');check('healthy_actual_boot',record['initial']['heap_integrity'] and record['initial']['watchdog'] and not record['initial']['safe_mode']);check('original_reserves',record['initial']['floor']==65536 and record['initial']['block']==32768)
 if previous:
  assert previous['tested_components']==record['tested_components'],'Cannot reuse evidence for a different binary'
  record['reused_checks']=[]
 for entry in json.loads((R/'data/phase11/baseline.json').read_text())['legacy']:
  if previous and any(row['name']=='legacy_golden_'+str(entry['kind']) and row['status']=='passed' for row in previous['tests']):
   record['reused_checks'].append({'name':'legacy_golden_'+str(entry['kind']),'status':'passed','source':'technical-'+sys.argv[2]+'.json','scope':'Actual same-binary prior result, not a newly executed check'});continue
  f=s.pixel_generate(PixelConfig(category=entry['kind'],width=32,seed=17));check('legacy_golden_'+str(entry['kind']),f['metadata']['sha256']==entry['sha256'])
 for title in ['warrior','robot','sword','shield','medieval-house','sci-fi-facility','tree','stone','wood','metal','water','potion','isometric-tile']:
  reference=json.loads((R/'data/phase11/gallery/final'/(title+'-3.json')).read_text(encoding='utf-8'));f=render(AdvancedConfig(**reference['parameters']));check('PF11_exact_'+title,f['metadata']['sha256']==reference['sha256'] and f['metadata']['palette_sha256']==reference['palette_sha256'])
 p=AdvancedConfig(kind=7,subtype=0,semantic=0,quality=3,detail=90)
 for size in [16,24,32,48,64,96,128]:
  f=render(replace(p,width=size,height=size,bw=size,bh=size),'geometry'+str(size));check('new_geometry_native_'+str(size),len(f['pixels'])==size*size and max(f['pixels'])<128 and any(f['pixels']))
 full=render(p);parts=bytearray(4096)
 for y in [0,32]:
  for x in [0,32]:
   f=generate(s,replace(p,x=x,y=y,bw=32,bh=32))
   for row in range(32):parts[(y+row)*64+x:(y+row)*64+x+32]=f['pixels'][row*32:(row+1)*32]
 check('depth_geometry_full_vs_four_global_crops_exact',bytes(parts)==full['pixels'])
 large=render(replace(p,width=256,height=256,bw=128,bh=128),'geometry256');check('physical_geometry256_bounded_crops',len(large['metadata']['crop_status'])==4 and max(row['arena_bytes'] for row in large['metadata']['crop_status'])<=16384)
 for kind,sub in [(7,0),(7,1),(7,2),(8,0),(8,1),(8,2),(8,3),(9,0),(9,1)]:
  hashes=[]
  for angle in [0,25,50,75]:hashes.append(render(replace(p,kind=kind,subtype=sub,semantic=angle),f'view-{kind}-{sub}-{angle}')['metadata']['sha256'])
  check(f'actual_quarter_turn_views_{kind}_{sub}',len(set(hashes))>=2)
 # Match image and firmware for raw/compact paths; no baud/deadline changes.
 for name,q in [('warrior64',AdvancedConfig()),('house64',AdvancedConfig(kind=2)),('building256',AdvancedConfig(kind=2,width=256,height=256,bw=128,bh=128))]:
  pair=[]
  for compact in [False,True]:
   before=(c.transport.rx,c.transport.tx,c.transport.requests);f=render(q,compact=compact);pair.append(f);record['benchmarks'].append({'workload':name,'optimized':compact,**record['samples'][-1],'whole_operation_wire_rx':c.transport.rx-before[0],'whole_operation_wire_tx':c.transport.tx-before[1],'whole_operation_requests':c.transport.requests-before[2]})
  check('raw_vs_RLE_identical_'+name,pair[0]['pixels']==pair[1]['pixels'] and pair[0]['palette']==pair[1]['palette'])
  if q.width==64:check('RLE_reduces_payload_'+name,pair[1]['metadata']['transfer_bytes']<pair[0]['metadata']['transfer_bytes'])
 # Negative candidates preserve the previous complete result.
 before=s.call('PIX_ASTATUS');bad=replace(p,kind=30);values=list(asdict(bad).values());wire=','.join(map(str,values[:16]))+' '+','.join(map(str,values[16:]));check('unknown_recipe_rejected',c.request('PIX_ADV '+wire)['code']=='E_VALUE');check('rejected_candidate_preserves_crc',s.call('PIX_ASTATUS')['crc']==before['crc'])
 info=s.call('PIX_CVIEW');tid=info['id'];check('compact_view_wrong_offset_rejected',c.request(f'ASSET_READ {tid}:1 1')['code']=='E_ORDER');check('compact_view_blocks_new_generation',c.request('PIX_ADV '+p.wire())['code']=='E_BUSY');c.hello();check('HELLO_revokes_old_compact_view',c.request(f'ASSET_READ {tid}:0 1')['code']=='E_TRANSFER')
 q=replace(p,width=128,height=128,bw=128,bh=128);rev=s.call('PIX_ADV '+q.wire())['revision'];check('stale_cancel_rejected',c.request('PIX_CANCEL '+str(rev+1))['code']=='E_TRANSFER');start=time.perf_counter();s.call('PIX_CANCEL '+str(rev));st=s.call('PIX_ASTATUS');record['cancel_seconds']=time.perf_counter()-start;check('new_geometry_actual_cancel',st['cancelled'] and not st['ready'] and not st['busy'])
 # Exact descriptor replay + host planned evolution, actual device pixels.
 descriptor=AssetDescriptor.create(asdict(p),'Validation cottage');roundtrip=AssetDescriptor.loads(descriptor.dumps());check('descriptor_identity_roundtrip',roundtrip.identity==descriptor.identity)
 frames=dispatch(s,'advanced_collection',{'configs':[child.config for child in evolve([descriptor],seed=20,count=3,locked=['Structure','Style / detail','Palette'],mutation=100)]});check('actual_evolution_collection',len(frames)==3 and all(frame['metadata']['origin']=='ESP32' for frame in frames));check('locked_structure_replay',frames[0]['pixels']==render(p)['pixels'])
 prompt=interpret_prompt('Ultra timber cottage warm lighting no outline');check('supported_prompt_review',prompt.complete);f=render(AdvancedConfig(**prompt.config),'prompt-cottage');check('actual_prompt_to_ESP32',bool(f['pixels']))
 s.start('filevault');owned.append('filevault');v=FileVault(c);protected=json.loads((R/'userdata/phase20-preservation.json').read_text(encoding='utf-8'));path='/p20'+secrets.token_hex(3)+'.png';paths.append(path);f=render(p);dispatch(s,'advanced_save',{'config':asdict(p),'sha256':f['metadata']['sha256'],'image_sha256':f['metadata']['image_sha256'],'path':path});local=folder/'vault-roundtrip.png';v.download(path,local)
 from PIL import Image
 check('new_geometry_FileVault_PNG_exact',Image.open(local).convert('RGBA').tobytes()==image(f).convert('RGBA').tobytes());v.call('FV_DELETE '+path);paths.clear()
 check('existing_FileVault_directories',set(v.walk()[0])==set(protected['directories']));check('existing_FileVault_paths',set(v.walk()[1])==set(protected['files']));check('existing_FileVault_hashes',all(v.stat(path)['sha256']==value['sha256'] for path,value in protected['files'].items()));record['preserved_files']=len(protected['files'])
 s.start('biosim');owned.append('biosim');s.bio_new(BioConfig(width=16,capacity=32,initial=8));s.bio_control('step',5);f=render(p);check('BioSim_geometry_coexistence',s.call('BIO_STATUS')['tick']>=5);record['coexistence']=s.call('STATUS');check('coexistence_reserves',record['coexistence']['heap']>=65536 and record['coexistence']['largest']>=32768)
 for app in reversed(owned):s.call('STOP '+app)
 owned.clear();s.call('STOP pixelforge');heaps=[]
 for _ in range(6):render(p);s.call('STOP pixelforge');heaps.append(s.call('STATUS')['heap'])
 record['cleanup_heaps']=heaps;check('six_cleanup_cycles_stable',max(heaps)-min(heaps)<=512);check('unsafe_resource_admission_rejected',c.request('START oversize-demo')['code']=='E_RESOURCE')
except Exception as e:record['error']=str(e);save();raise
finally:
 for path in paths:
  try:FileVault(c).call('FV_DELETE '+path)
  except Exception:pass
 for name in reversed(owned+['pixelforge']):
  try:s.call('STOP '+name)
  except Exception:pass
 try:record['final']=s.call('STATUS')
 except Exception:pass
 save();c.close()
print('Physical checks:',len(record['tests']))
