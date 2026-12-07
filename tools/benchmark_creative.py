"""Physical placement/visualization benchmarks; no assumed dual-core speedup."""
import argparse,json,statistics,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from desktop.studio import Studio,BioConfig,PixelConfig
from validate_core import connect
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--label',default='benchmarks');a=p.parse_args();folder=ROOT/'data/phase04'/a.label;folder.mkdir(parents=True,exist_ok=True)
    output=folder/'benchmark.json'
    if output.exists():raise RuntimeError('Benchmark evidence already exists')
    result={'tests':[],'placement':[],'refresh':[],'build':json.loads((ROOT/'builds/core/sha256.json').read_text())}
    def save():output.write_text(json.dumps(result,indent=2))
    def check(n,ok):result['tests'].append({'name':n,'status':'passed' if ok else 'failed'});save();assert ok,n
    with (folder/'benchmark.jsonl').open('w') as e:
        c=connect(e);s=Studio(c);boot=s.call('STATUS')['boots']
        try:
            if s.call('STATUS')['wifi']:s.call('STOP wifi')
            for pixel_core in [0,1]:
                for app in ['biosim','pixelforge']:c.request('STOP '+app)
                s.call('BIO_CORE 0');s.call('PIX_CORE '+str(pixel_core))
                s.bio_new(BioConfig(width=64,capacity=256,initial=128,seed=851,environment=4,regeneration=32,hazards=0,rate=100));s.call('BIO_RUN 100');s.start('pixelforge')
                before=s.call('BIO_STATUS');started=time.monotonic();images=[]
                for i in range(6):images.append(s.pixel_generate(PixelConfig(category=28,width=128,seed=500+i,complexity=16))['metadata'])
                after=s.call('BIO_STATUS');seconds=time.monotonic()-started
                result['placement'].append({'bio_core':0,'pixel_core':pixel_core,'seconds':seconds,'ticks':after['tick']-before['tick'],'observed_tps':(after['tick']-before['tick'])/seconds,'pixel_median_generation_us':statistics.median(m['device_status']['generation_us'] for m in images),'images':images,'bio':after,'system':s.call('STATUS')});save()
                check('placement_workloads_executed',after['tick']>before['tick'] and after['core']==0 and all(m['device_status']['core']==pixel_core for m in images));s.call('BIO_PAUSE')
            for app in ['biosim','pixelforge']:c.request('STOP '+app)
            s.call('BIO_CORE 0');s.call('PIX_CORE 1')
            for refresh in [0,.5,2]:
                s.bio_new(BioConfig(width=64,capacity=256,initial=128,seed=9,environment=4,regeneration=32,hazards=0,rate=100));s.call('BIO_RUN 100');before=s.call('BIO_STATUS');start=time.monotonic();next_frame=start;frames=[]
                while time.monotonic()-start<6:
                    if refresh and time.monotonic()>=next_frame:
                        frame=s.bio_frame();view=frame['view'];frames.append({'bytes':view['transfer_bytes'],'seconds':view['transfer_seconds'],'mode':view['metadata']['mode']});next_frame+=1/refresh
                    else:time.sleep(.02)
                s.call('BIO_PAUSE');after=s.call('BIO_STATUS');seconds=time.monotonic()-start
                result['refresh'].append({'transport':'USB','requested_refresh_hz':refresh,'actual_frames':len(frames),'seconds':seconds,'observed_tps':(after['tick']-before['tick'])/seconds,'frames':frames,'statistics':after});save();check('refresh_keeps_simulation_progressing',after['tick']>before['tick'])
            s.start('pixelforge');s.pixel_generate(PixelConfig(width=32));s.start('filevault');s.call('BIO_RUN 50');s.call('START pulse');time.sleep(.3);apps=s.call('APPS')
            check('core_demo_with_creative_services',all(next(x for x in apps if x['id']==name)['state']=='running' for name in ['biosim','pixelforge','filevault','pulse']));s.call('STOP pulse');s.call('BIO_PAUSE')
            for app in ['biosim','pixelforge']:s.call('STOP '+app)
            time.sleep(.3);result['clean_heap']=[s.call('STATUS') for _ in range(8)];check('post_workload_heap_stable',max(d['heap'] for d in result['clean_heap'])-min(d['heap'] for d in result['clean_heap'])<1024)
            check('benchmark_no_restart_integrity',s.call('STATUS')['boots']==boot and all(d['heap_integrity'] for d in result['clean_heap']))
        except Exception as ex:result['error']=repr(ex);raise
        finally:c.close();save()
if __name__=='__main__':main()
