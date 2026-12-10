"""Focused actual-hardware acceptance, no synthetic generated-image substitutes."""
from pathlib import Path
import sys,json,time,hashlib,zlib,secrets
from dataclasses import replace,asdict
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from desktop.protocol import Client,SerialTransport,ProtocolError
from desktop.studio import Studio,PixelConfig,export_image
from desktop.advanced import AdvancedConfig,assemble,generate,image,export,dispatch
from desktop.filevault import FileVault
label=sys.argv[1];assert label.isalnum();out=R/'data/phase11'/('validation-'+label+'.json');assert not out.exists();folder=R/'data/phase11/gallery'/label;folder.mkdir(parents=True)
c=Client(SerialTransport());c.hello();s=Studio(c);v=FileVault(c);record={'role':__doc__,'firmware':c.handshake['firmware'],'tests':[],'samples':[]};owned=[];paths=[]
def save():out.write_text(json.dumps(record,indent=2)+'\n')
def check(name,ok):record['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save();assert ok,name
def render(p,name=None):
 f=assemble(s,p);record['samples'].append({'label':name,**f['metadata']})
 if name:image(f).save(folder/(name+'.png'))
 save();return f
try:
 record['initial']=s.call('STATUS');check('healthy_boot',record['initial']['heap_integrity'] and record['initial']['watchdog'] and not record['initial']['safe_mode'])
 baseline=json.loads((R/'data/phase11/baseline.json').read_text())
 for entry in baseline['legacy']:
  f=s.pixel_generate(PixelConfig(category=entry['kind'],width=32,seed=17));check('legacy_algorithm_'+str(entry['kind']),f['metadata']['sha256']==entry['sha256'])
 p=AdvancedConfig();f=render(p,'warrior64');check('deterministic_repeat',render(p)['pixels']==f['pixels'])
 for n in [16,24,32,48,64,96,128]:
  a=render(replace(p,width=n,height=n,bw=n,bh=n),'native'+str(n));check('native_resolution_'+str(n),len(a['pixels'])==n*n and max(a['pixels'])<128)
 a=render(replace(p,width=64,height=32,bh=32,kind=5),'diamond64x32');check('dedicated_diamond_transparency',image(a).size==(64,32) and a['pixels'][0]==0 and a['pixels'][32+16*64]!=0)
 # Equivalence: assemble small crops from global coordinates, no independent tile seeds.
 full=render(replace(p,kind=2),'full-building64');parts=bytearray(4096)
 for y in range(0,64,32):
  for x in range(0,64,32):
   b=generate(s,replace(p,kind=2,x=x,y=y,bw=32,bh=32))
   for row in range(32):parts[(y+row)*64+x:(y+row)*64+x+32]=b['pixels'][row*32:(row+1)*32]
 check('full_vs_global_coordinate_crop_bit_exact',bytes(parts)==full['pixels'])
 large=render(replace(p,width=256,height=256,bw=128,bh=128,kind=2),'building256');check('physical256_bounded_four_crops',len(large['metadata']['crop_status'])==4 and len(large['pixels'])==65536)
 tones=set()
 for m in range(21):
  a=render(replace(p,kind=4,material=m,quality=3,detail=100),'material'+str(m));raw=a['pixels'];w=64
  check('material_'+str(m)+'_tile_edges',raw[:w]==raw[-w:] and raw[::w]==raw[w-1::w]);tones.add(hashlib.sha256(bytes(v-(2+m*5) for v in raw)).hexdigest())
 check('materials_distinct_structural_tone_patterns',len(tones)>=15);record['distinct_material_patterns']=len(tones)
 for st in range(11):render(replace(p,kind=3 if st==10 else 2,style=st,quality=3),'style'+str(st))
 check('all_style_presets_executed',True)
 details=[render(replace(p,detail=d,quality=3))['metadata']['sha256'] for d in [0,40,75,100]];check('structured_detail_changes',len(set(details))>=3)
 check('directional_light_changes',render(replace(p,light=3))['pixels']!=render(replace(p,light=7))['pixels'])
 check('colored_light_changes_actual_palette',render(replace(p,lightColor=0x6699ff))['palette']!=f['palette'])
 opaque=render(replace(p,transparent=0));check('opaque_background_export',image(opaque).convert('RGBA').getpixel((0,0))[3]==255)
 prior=s.call('PIX_ASTATUS');bad=replace(p,x=0xffffffff);fields=list(asdict(bad).values());wire=','.join(map(str,fields[:16]))+' '+','.join(map(str,fields[16:]));check('invalid_coordinates_rejected',c.request('PIX_ADV '+wire)['code']=='E_VALUE');check('failed_candidate_preserves_ready_crc',s.call('PIX_ASTATUS')['crc']==prior['crc'])
 # Explicit finite cancellation: actual busy generation, stale-revision rejection and cleanup.
 q=replace(p,width=128,height=128,bw=128,bh=128,quality=3);rev=s.call('PIX_ADV '+q.wire())['revision'];check('stale_cancellation_rejected',c.request('PIX_CANCEL '+str(rev+1))['code']=='E_TRANSFER');t=time.monotonic();s.call('PIX_CANCEL '+str(rev));st=s.call('PIX_ASTATUS');record['cancel_observed_seconds']=time.monotonic()-t;check('actual_cancellation_no_ready_partial',st['cancelled'] and not st['busy'] and not st['ready'])
 s.start('filevault');owned.append('filevault');path='/p11'+secrets.token_hex(3)+'.png';paths.append(path);saveframe=render(p);dispatch(s,'advanced_save',{'config':asdict(p),'sha256':saveframe['metadata']['sha256'],'path':path});local=folder/'vault-readback.png';v.download(path,local);check('advanced_FileVault_verified_PNG',local.read_bytes() and image(saveframe).convert('RGBA').tobytes()==__import__('PIL.Image',fromlist=['Image']).open(local).convert('RGBA').tobytes());v.call('FV_DELETE '+path);paths.clear()
 protected=json.loads((R/'userdata/phase11-preservation.json').read_text());check('existing_file_path_set_preserved',set(v.walk()[1])==set(protected));check('existing16_file_hashes_preserved',all(v.stat(k)['sha256']==d['sha256'] for k,d in protected.items()));record['preserved_files']=len(protected)
 s.start('biosim');owned.append('biosim');from desktop.studio import BioConfig;s.bio_new(BioConfig(width=16,capacity=32,initial=8));s.bio_control('step',2);a=render(replace(p,width=128,height=128,bw=128,bh=128));check('BioSim_coexistence_progress',s.call('BIO_STATUS')['tick']>=2);record['coexistence']=s.call('STATUS');check('unchanged_reserves',record['coexistence']['floor']==65536 and record['coexistence']['block']==32768 and record['coexistence']['heap']>=65536 and record['coexistence']['largest']>=32768)
 for name in reversed(owned):s.call('STOP '+name)
 owned.clear();s.call('STOP pixelforge');heaps=[]
 for i in range(8):render(p);s.call('STOP pixelforge');heaps.append(s.call('STATUS')['heap'])
 record['cleanup_heap_samples']=heaps;check('repeated_cleanup_stable',max(heaps)-min(heaps)<=512)
 check('resource_admission_rejects_unsafe_demo',c.request('START oversize-demo')['code']=='E_RESOURCE')
except Exception as e:record['error']=str(e);save();raise
finally:
 for path in paths:
  try:v.call('FV_DELETE '+path)
  except Exception:pass
 for name in reversed(owned+['pixelforge']):
  try:s.call('STOP '+name)
  except Exception:pass
 record['final']=s.call('STATUS');save();c.close()
print('Passed',len(record['tests']),'actual checks')
