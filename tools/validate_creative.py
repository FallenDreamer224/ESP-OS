"""Physical Phase 0.4 acceptance. Every algorithm result comes from the ESP32."""
import argparse
from dataclasses import asdict
import hashlib,json,statistics,struct,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from desktop.studio import Studio,BioConfig,PixelConfig,CATEGORIES,SIZES,export_image,export_sheet,indexed_image
from desktop.filevault import FileVault
from desktop.protocol import ProtocolError
from validate_core import connect

ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--label',required=True);p.add_argument('--images',type=int,default=100);p.add_argument('--soak',type=int,default=60);args=p.parse_args()
    if not args.label.replace('-','').isalnum() or len(args.label)>18:raise ValueError('Use a short alphanumeric label')
    folder=ROOT/'data/phase04'/args.label;folder.mkdir(parents=True,exist_ok=True)
    path=folder/'hardware.json'
    if path.exists():raise RuntimeError('Evidence label already exists; choose a new label')
    artwork=folder/'artwork';artwork.mkdir();worlds=folder/'worlds';worlds.mkdir()
    result={'tests':[],'bio_benchmarks':[],'images':[],'samples':[],'build':json.loads((ROOT/'builds/core/sha256.json').read_text())}
    def save():path.write_text(json.dumps(result,indent=2),encoding='utf-8')
    def check(name,ok,detail=None):
        result['tests'].append({'name':name,'status':'passed' if ok else 'failed','detail':detail});save();print(name,bool(ok),flush=True)
        if not ok:raise AssertionError(name)
    with (folder/'hardware.jsonl').open('w',encoding='utf-8') as evidence:
        client=connect(evidence);studio=Studio(client);vault=FileVault(client);namespace='/p04-'+args.label
        def request(text,expected='OK'):
            r=client.request(text);check(text.split()[0]+'_'+expected,r['code']==expected,r['code']);return r['data']
        def step(count,timeout=60):
            studio.call('BIO_STEP '+str(count));start=time.monotonic()
            while True:
                state=studio.call('BIO_STATUS')
                if not state['pending']:return state,time.monotonic()-start
                if time.monotonic()-start>timeout:raise TimeoutError('BioSim step deadline')
                time.sleep(.02)
        def sample(stage):
            result['samples'].append({'stage':stage,**studio.call('STATUS')});save()
        def consistent(frame):
            s=frame['stats'];v=frame['view'];organisms=v['organisms'];grid=v['grid']
            check('population_snapshot_consistent',len(organisms)==s['population'])
            check('population_accounting',s['population']+s['deaths']==s['initial_population']+s['births'])
            check('energy_snapshot_consistent',sum(o['energy'] for o in organisms)==s['energy_sum'])
            check('resource_snapshot_consistent',sum(c&15 for c in grid)==s['resources'])
            check('trait_population_consistent',sum(s['metabolism'])==s['population'] and sum(s['genomes'])==s['population'])
            check('movement_and_occupancy_valid',len({o['cell'] for o in organisms})==len(organisms) and all(grid[o['cell']]>>4 not in [1,2] for o in organisms))
        try:
            check('production_04_negotiated',client.handshake['firmware']=='0.4.0' and 'asset1536' in client.handshake['capabilities'])
            for app in ['biosim','pixelforge']:client.request('STOP '+app)
            if studio.call('STATUS')['wifi']:studio.call('STOP wifi')
            sample('idle');studio.start('filevault');check('private_test_namespace_new',not vault.exists(namespace));vault.call('FV_MKDIR '+namespace)
            initial=studio.bio_new(BioConfig(width=32,capacity=32,initial=1,environment=3,food=0,hazards=0,regeneration=0))
            oid=initial['view']['organisms'][0]['id'];before=studio.call('BIO_INSPECT '+str(oid));step(1);after=studio.call('BIO_INSPECT '+str(oid))
            check('energy_accounting_exact',after['energy']==before['energy']-1-before['metabolism']-int((after['x'],after['y'])!=(before['x'],before['y'])))
            check('aging_single_tick',after['age']==before['age']+1)
            cfg=BioConfig(width=32,capacity=128,initial=32,seed=734,environment=4,mutation=0,hazards=0,regeneration=16)
            studio.bio_new(cfg);step(40);a=studio.bio_frame();consistent(a)
            check('reproduction_observed',a['stats']['births']>0)
            living={o['id']:o for o in a['view']['organisms']};child=next(o for o in living.values() if o['id']>cfg.initial and o['lineage'] in living)
            parent=studio.call('BIO_INSPECT '+str(child['lineage']));child_state=studio.call('BIO_INSPECT '+str(child['id']))
            check('inherited_traits',all(parent[k]==child_state[k] for k in ['movement','metabolism','sense','reproduction_threshold','genome','behavior']))
            check('no_mutations_when_disabled',a['stats']['mutations']==0)
            studio.bio_new(cfg);step(40);b=studio.bio_frame()
            check('seed_replay_full_state',a['stats']['crc']==b['stats']['crc'] and a['view']['grid']==b['view']['grid'] and a['view']['organisms']==b['view']['organisms'])
            cfg=BioConfig(width=64,capacity=256,initial=64,seed=42,environment=4,mutation=1000,hazards=0,regeneration=32)
            studio.bio_new(cfg);step(2000);frame=studio.bio_frame();consistent(frame)
            check('multi_generation_evolution',frame['stats']['generation']>=3 and frame['stats']['births']>100 and frame['stats']['deaths']>0,frame['stats'])
            check('mutation_frequency_exact_at_1000',frame['stats']['mutations']==frame['stats']['births'])
            save_path=namespace+'/state.bsv';studio.bio_save(save_path);saved=studio.call('BIO_STATUS');request('BIO_SAVE '+save_path+' state','E_EXISTS');request('BIO_SAVE '+save_path+' state:replace');expected,_=step(50)
            studio.bio_load(save_path);restored=studio.call('BIO_STATUS');actual,_=step(50)
            check('saved_full_state_integrity',restored['crc']==saved['crc'])
            check('restored_subsequent_determinism',expected['crc']==actual['crc'])
            cfg_path=namespace+'/config.bsc';studio.bio_save(cfg_path,'config');studio.bio_load(cfg_path)
            check('configuration_round_trip',studio.call('BIO_STATUS')['tick']==0 and studio.call('BIO_STATUS')['seed']==42)
            local=folder/'state.bsv';vault.download(save_path,local,True);bad=bytearray(local.read_bytes());bad[-1]^=1;(folder/'bad.bin').write_bytes(bad);vault.upload(folder/'bad.bin',namespace+'/bad.bin')
            crc=studio.call('BIO_STATUS')['crc'];request('BIO_LOAD '+namespace+'/bad.bin','E_SAVE');check('invalid_load_preserves_state',studio.call('BIO_STATUS')['crc']==crc)
            bad[4]=2;(folder/'bad.bin').write_bytes(bad);vault.upload(folder/'bad.bin',namespace+'/bad.bin',True);request('BIO_LOAD '+namespace+'/bad.bin','E_SAVE')
            studio.call('BIO_RUN 40');time.sleep(.3);running=studio.call('BIO_STATUS');studio.call('BIO_PAUSE');paused=studio.call('BIO_STATUS');time.sleep(.15)
            check('run_pause_physical',running['running'] and running['tick']>0 and studio.call('BIO_STATUS')['tick']==paused['tick'])
            one,_=step(1);check('single_step',one['tick']==paused['tick']+1)
            studio.call('BIO_STEP 20000');studio.call('BIO_CANCEL');check('step_cancellation',studio.call('BIO_STATUS')['pending']==0)
            studio.bio_new(BioConfig(width=32,capacity=32,initial=16,seed=3,environment=0,food=0,hazards=100,regeneration=0));extinct,_=step(50)
            check('hazards_death_extinction',extinct['population']==0 and extinct['extinctions']==1 and extinct['deaths']==16+extinct['births'],extinct)
            step(10);check('no_spontaneous_repopulation',studio.call('BIO_STATUS')['population']==0)
            studio.bio_new(BioConfig(width=32,capacity=32,initial=0,seed=5,food=0,hazards=0,regeneration=8));regenerated,_=step(10)
            check('resource_regeneration_without_organisms',regenerated['resources']>0 and regenerated['population']==0)
            for width in [16,32,64,96,128]:
                cfg=BioConfig(width=width,capacity=min(1024,width*4),initial=min(256,width),seed=71,environment=4,mutation=100,hazards=0,regeneration=32)
                studio.bio_new(cfg);state,seconds=step(200);frame=studio.bio_frame();consistent(frame)
                (worlds/f'world-{width}.bin').write_bytes(frame['view']['grid']);(worlds/f'world-{width}.json').write_text(json.dumps({'config':asdict(cfg),'stats':state,'view':frame['view']['metadata'],'organisms':frame['view']['organisms']},indent=2))
                result['bio_benchmarks'].append({'width':width,'configured_capacity':cfg.capacity,'population':state['population'],'steps':200,'wall_seconds':seconds,'observed_step_tps':200/seconds,'snapshot_bytes':frame['view']['transfer_bytes'],'transfer_seconds':frame['view']['transfer_seconds'],**state});sample('bio_'+str(width))
            studio.bio_new(BioConfig(width=64,capacity=128,initial=16,seed=13,hazards=0));studio.bio_frame();step(1);delta=studio.bio_frame()
            check('incremental_world_update',delta['view']['metadata']['mode']=='delta',delta['view']['metadata'])
            info=studio.call('BIO_VIEW -');request(f"ASSET_READ {info['id']+1}:0 1",'E_TRANSFER');request(f"ASSET_READ {info['id']}:1 1",'E_ORDER');request(f"ASSET_READ {info['id']}:0 1537",'E_LENGTH');request('STOP biosim','E_BUSY');studio.call('ASSET_CANCEL '+str(info['id']));expired=studio.call('BIO_VIEW -');time.sleep(15.4);request(f"ASSET_READ {expired['id']}:0 1",'E_TRANSFER')
            studio.call('BIO_VIEW -');client.close();client=connect(evidence);studio=Studio(client);vault=FileVault(client);check('reconnect_cleans_ram_view',studio.bio_frame()['view'] is not None)
            request('BIO_NEW 129,128,32,1,0,60,8,8,4,20','E_VALUE');request('BIO_NEW 32,,32,1,0,60,8,8,4,20','E_INPUT')
            request('STOP biosim');studio.start('pixelforge');sample('pixel_started')
            fingerprints=set();representatives=[]
            for i in range(max(100,args.images)):
                config=PixelConfig(category=i%33,width=SIZES[i%len(SIZES)],seed=1000+i,preset=(i//7)%6,symmetry=1 if i%33<10 else 0,complexity=4+(i%4),detail=5)
                frame=studio.pixel_generate(config);meta=frame['metadata'];check('device_image_integrity',len(frame['pixels'])==config.width**2 and all(v<config.colors for v in frame['pixels']),{'image':i,'category':config.category,'width':config.width})
                export_image(frame,artwork/f'{i:03d}-{config.category:02d}-{config.width}.png');result['images'].append(meta);fingerprints.add(meta['sha256']);save()
                if i<33:
                    repeated=studio.pixel_generate(config);check('pixel_seed_determinism',frame['pixels']==repeated['pixels'] and frame['palette']==repeated['palette'],config.category)
                if i<24:representatives.append(frame)
                with Image.open(artwork/f'{i:03d}-{config.category:02d}-{config.width}.png') as image:
                    check('indexed_png_round_trip',image.mode=='P' and image.tobytes()==frame['pixels'] and bytes(image.getpalette()[:config.colors*3])==frame['palette'])
                if i%10==0:sample('generation_'+str(i))
            check('diverse_category_results',len(fingerprints)>90,len(fingerprints));export_sheet(representatives,artwork/'representative-sheet.png',6)
            with Image.open(artwork/'representative-sheet.png') as sheet:check('sprite_sheet_export',sheet.mode=='RGBA' and sheet.width==128*6 and sheet.height==128*4)
            for symmetry in [1,2,3]:
                frame=studio.pixel_generate(PixelConfig(category=1,width=32,symmetry=symmetry));array=np.frombuffer(frame['pixels'],np.uint8).reshape(32,32)
                check('symmetry_rules',((symmetry&1)==0 or np.array_equal(array,array[:,::-1])) and ((symmetry&2)==0 or np.array_equal(array,array[::-1,:])))
            for category in range(10,17):
                frame=studio.pixel_generate(PixelConfig(category=category,width=32,symmetry=0));array=np.frombuffer(frame['pixels'],np.uint8).reshape(32,32)
                check('tileable_edges',np.array_equal(array[:,0],array[:,-1]) and np.array_equal(array[0,:],array[-1,:]),category)
            frame=studio.pixel_generate(PixelConfig(category=0,width=16,colors=2),custom_palette='112233aabbcc')
            check('custom_palette_exact',frame['palette']==bytes.fromhex('112233aabbcc'))
            check('transparent_index',0 in frame['pixels']);opaque=studio.pixel_generate(PixelConfig(category=0,width=16,colors=2,transparent=0));check('opaque_background',set(opaque['pixels'])=={0,1} and not opaque['metadata']['device_status']['transparent'] and indexed_image(opaque).convert('RGBA').getextrema()[3]==(255,255))
            for command,code in [('PIX_GEN 33,32,1,16,0,0,30,50,1,65,50,4,5,1 -','E_VALUE'),('PIX_GEN 0,129,1,16,0,0,30,50,1,65,50,4,5,1 -','E_VALUE'),('PIX_GEN 0,32,1,1,0,0,30,50,1,65,50,4,5,1 -','E_VALUE'),('PIX_GEN 0,32,1,16,0,0,30,50,1,65,50,4,5,1 xyz','E_PALETTE')]:request(command,code)
            slow=PixelConfig(category=25,width=128,complexity=8);studio.call('PIX_GEN '+slow.wire()+' -');studio.call('PIX_CANCEL');cancelled=studio.call('PIX_STATUS');check('pixel_generation_cancel',cancelled['cancelled'] and not cancelled['ready'] and not cancelled['busy'])
            final=studio.pixel_generate(PixelConfig(category=21,width=64,seed=876));studio.pixel_save(namespace+'/image.pxi');saved=folder/'image.pxi';vault.download(namespace+'/image.pxi',saved,True);data=saved.read_bytes();header_size=struct.unpack_from('<H',data,6)[0]
            check('device_filevault_indexed_save',data[:4]==b'PX04' and data[header_size:]==final['pixels']);request('PIX_SAVE '+namespace+'/image.pxi','E_EXISTS');request('PIX_SAVE '+namespace+'/image.pxi CONFIRM')
            for cycle in range(20):
                request('STOP pixelforge');request('START biosim');request('STOP biosim');request('START pixelforge')
                check('switch_heap_integrity',studio.call('STATUS')['heap_integrity'])
            request('STOP pixelforge');sample('after_switches')
            # Max configured population: autonomous run, real births/deaths/mutations.
            cfg=BioConfig(width=128,capacity=1024,initial=768,seed=99,environment=4,mutation=150,hazards=0,regeneration=64,rate=100)
            studio.bio_new(cfg);studio.call('BIO_RUN 100');start=time.monotonic();history=[];boot=studio.call('STATUS')['boots']
            while time.monotonic()-start<args.soak:
                state=studio.call('BIO_STATUS');history.append(state);check('soak_population_and_accounting',state['population']<=1024 and state['population']+state['deaths']==cfg.initial+state['births']);sample('bio_max_soak');time.sleep(1)
            studio.call('BIO_PAUSE');result['bio_soak']={'duration':time.monotonic()-start,'history':history,'final':studio.call('BIO_STATUS')}
            check('maximum_population_reached',max(s['population'] for s in history)==1024)
            check('soak_generations_birth_death_mutation',history[-1]['generation']>=3 and history[-1]['births']>100 and history[-1]['deaths']>100 and history[-1]['mutations']>0)
            check('no_watchdog_or_restart',studio.call('STATUS')['boots']==boot and not studio.call('STATUS')['safe_mode'])
            # Exercise concurrency at modest, useful settings without changing margins.
            studio.bio_new(BioConfig(width=64,capacity=256,initial=64,seed=5,environment=4,regeneration=16));studio.call('BIO_RUN 50');studio.start('pixelforge');studio.start('filevault')
            frame=studio.pixel_generate(PixelConfig(category=28,width=64,complexity=8));check('bio_pixel_filevault_concurrent',studio.call('BIO_STATUS')['tick']>0 and frame['metadata']['origin']=='ESP32');sample('bio_pixel_vault')
            studio.call('BIO_PAUSE');prior=studio.call('BIO_STATUS')['crc'];old_floor=studio.call('STATUS')['floor'];request('SET floor 200000');request('BIO_NEW 128,1024,768,1,4,50,64,8,0,20','E_RESOURCE');check('rejected_resize_preserves_world',studio.call('BIO_STATUS')['crc']==prior);request('SET floor '+str(old_floor))
            request('STOP biosim');request('STOP pixelforge');sample('cleaned');check('final_allocator_integrity',studio.call('STATUS')['heap_integrity']);check('margins_preserved',studio.call('STATUS')['floor']==65536 and studio.call('STATUS')['block']==32768)
            for name in ['state.bsv','config.bsc','bad.bin','image.pxi']:vault.call('FV_DELETE '+namespace+'/'+name)
            vault.call('FV_DELETE '+namespace);result['final']=studio.call('STATUS')
        except Exception as exc:result['error']=repr(exc);save();raise
        finally:client.close();save()
    print(json.dumps({'checks':len(result['tests']),'images':len(result['images']),'failed':sum(t['status']=='failed' for t in result['tests'])}))
if __name__=='__main__':main()
