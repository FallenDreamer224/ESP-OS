"""Final-binary environment, palette, persistence and ownership edge cases."""
import hashlib,json,sys,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from desktop.studio import Studio,BioConfig,PixelConfig,export_image,indexed_image
from desktop.filevault import FileVault
from validate_core import connect
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'data/phase04/edges'
def main():
    D.mkdir(exist_ok=True);result={'tests':[],'environments':[],'images':[],'build':json.loads((ROOT/'builds/core/sha256.json').read_text())}
    def save():(D/'edges.json').write_text(json.dumps(result,indent=2))
    def check(n,ok,detail=None):
        result['tests'].append({'name':n,'status':'passed' if ok else 'failed','detail':detail});save();print(n,ok,flush=True)
        if not ok:raise AssertionError(n)
    with (D/'edges.jsonl').open('w') as evidence:
        c=connect(evidence);s=Studio(c);v=FileVault(c);old_quota=None
        def request(cmd,expected):
            r=c.request(cmd);check(cmd.split()[0]+'_'+expected,r['code']==expected,r['code']);return r['data']
        try:
            for name in ['biosim','pixelforge']:c.request('STOP '+name)
            s.start('filevault');namespace='/p04-edges';check('edge_namespace_new',not v.exists(namespace));v.call('FV_MKDIR '+namespace)
            fingerprints=[]
            for environment in range(7):
                config=BioConfig(seed=287,environment=environment);a=s.bio_new(config);b=s.bio_new(config)
                check('environment_seed_repeat',a['stats']['crc']==b['stats']['crc']);digest=hashlib.sha256(a['view']['grid']).hexdigest();fingerprints.append(digest)
                result['environments'].append({'configuration':asdict(config),'sha256':digest,'statistics':a['stats']});(D/f'environment-{environment}.bin').write_bytes(a['view']['grid']);save()
            check('distinct_environment_rules',len(set(fingerprints))==7)
            for colors in range(2,17):
                frame=s.pixel_generate(PixelConfig(category=6,width=8,colors=colors));check('every_palette_size',max(frame['pixels'])<colors and len(frame['palette'])==colors*3,colors)
            opaque=s.pixel_generate(PixelConfig(width=16,colors=2,transparent=0),custom_palette='000000ffffff');export_image(opaque,D/'opaque-two-colors.png')
            check('opaque_two_color_contrast',set(opaque['pixels'])=={0,1} and indexed_image(opaque).convert('RGBA').getextrema()[3]==(255,255))
            for category in range(10,17):
                frame=s.pixel_generate(PixelConfig(category=category,width=32,transparent=0,symmetry=0));a=np.frombuffer(frame['pixels'],np.uint8).reshape(32,32)
                check('opaque_tile_edges',np.array_equal(a[:,0],a[:,-1]) and np.array_equal(a[0,:],a[-1,:]),category)
            for category in [15,25,28,32]:
                frame=s.pixel_generate(PixelConfig(category=category,width=128,complexity=16,detail=16,symmetry=0));result['images'].append(frame['metadata']);export_image(frame,D/f'maximum-{category}.png');check('maximum_expensive_algorithms',len(frame['pixels'])==16384,category)
            slow=PixelConfig(category=25,width=128,complexity=8);accepted=s.call('PIX_GEN '+slow.wire()+' -');revision=accepted['revision'];request('PIX_CANCEL '+str(revision+1),'E_TRANSFER');check('wrong_generation_cancel_keeps_work',s.call('PIX_STATUS')['busy']);s.call('PIX_CANCEL '+str(revision));check('owned_generation_cancel',s.call('PIX_STATUS')['cancelled'])
            saved=s.bio_new(BioConfig(seed=17,environment=4));s.bio_save(namespace+'/state.bsv');before=s.call('BIO_STATUS')['crc'];saved_hash=v.stat(namespace+'/state.bsv')['sha256']
            request('BIO_SAVE /system/config state','E_PATH');old_quota=s.call('FV_STATUS')['quota'];used=s.call('FV_STATUS')['user_bytes'];s.call('FV_QUOTA '+str(max(4096,used)));request('BIO_SAVE '+namespace+'/overflow.bsv state','E_SPACE');s.call('FV_QUOTA '+str(old_quota))
            begun=s.call('FV_PUT '+namespace+'/interrupted.bin 1:'+hashlib.sha256(b'X').hexdigest());request('BIO_SAVE '+namespace+'/state.bsv state:replace','E_BUSY');s.call('FV_CANCEL '+str(begun['id']));check('busy_save_preserves_file',v.stat(namespace+'/state.bsv')['sha256']==saved_hash)
            s.call('RESTART');time.sleep(2);c.close();c=connect(evidence);s=Studio(c);v=FileVault(c);frame=s.bio_load(namespace+'/state.bsv');check('application_restart_persistence',frame['stats']['crc']==before and frame['stats']['seed']==17)
            v.download(namespace+'/state.bsv',D/'example-world.bsv',True);s.bio_save(namespace+'/config.bsc','config');v.download(namespace+'/config.bsc',D/'example-config.bsc',True)
            result['final']=s.call('STATUS');check('edge_heap_integrity',result['final']['heap_integrity'])
            for name in ['state.bsv','config.bsc']:v.call('FV_DELETE '+namespace+'/'+name)
            v.call('FV_DELETE '+namespace);s.call('STOP biosim')
        except Exception as ex:result['error']=repr(ex);raise
        finally:
            if old_quota is not None:
                try:c.request('FV_QUOTA '+str(old_quota))
                except Exception:pass
            c.close();save()
if __name__=='__main__':main()
