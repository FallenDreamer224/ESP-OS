"""Physical authenticated TCP engine visualization and coexistence validation."""
import hashlib,json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from desktop.protocol import Client,TcpTransport,ProtocolError
from desktop.studio import Studio,BioConfig,PixelConfig,export_image
from desktop.filevault import FileVault
from validate_core import connect
from wlan_phase04 import device_network
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'data/phase04/wireless'
def main():
    D.mkdir(exist_ok=True);result={'tests':[],'refresh':[],'images':[],'samples':[],'build':json.loads((ROOT/'builds/core/sha256.json').read_text())}
    def save():(D/'wireless.json').write_text(json.dumps(result,indent=2))
    def check(n,ok,detail=None):
        result['tests'].append({'name':n,'status':'passed' if ok else 'failed','detail':detail});save();print(n,ok,flush=True)
        if not ok:raise AssertionError(n)
    with (D/'wireless.jsonl').open('w') as e:
        usb=connect(e);u=Studio(usb);tcp=None;key=None
        def connection():
            c=Client(TcpTransport(),e);assert c.request('AUTH '+key['token'])['ok'];c.hello();return c
        try:
            for app in ['biosim','pixelforge']:usb.request('STOP '+app)
            if u.call('STATUS')['wifi']:u.call('STOP wifi')
            key=u.call('NETKEY');key_digest=hashlib.sha256((key['token']+key['password']).encode()).hexdigest();boot=u.call('STATUS')['boots']
            u.bio_new(BioConfig(width=64,capacity=256,initial=64,environment=4,regeneration=32));u.call('BIO_RUN 50');u.pixel_generate(PixelConfig(width=32));u.start('filevault');u.call('START wifi');check('wifi_activated_during_workloads',u.call('BIO_STATUS')['running']);result['samples'].append({'stage':'ap_with_engines',**u.call('STATUS')})
            with device_network(key,result,lambda:tcp.close() if tcp else None):
                tcp=Client(TcpTransport(),e);check('unauthenticated_engine_rejected',tcp.request('BIO_STATUS')['code']=='E_AUTH');tcp.close();tcp=None;time.sleep(.2)
                tcp=Client(TcpTransport(),e);bad=('0' if key['token'][0]!='0' else '1')+key['token'][1:];check('invalid_token_rejected',tcp.request('AUTH '+bad)['code']=='E_AUTH');tcp.close();tcp=None;time.sleep(.2)
                tcp=connection();s=Studio(tcp);v=FileVault(tcp);check('tcp_negotiates_engines','biosim' in tcp.handshake['capabilities']);check('tcp_credentials_private',tcp.request('NETKEY')['code']=='E_USB_ONLY')
                frame=s.bio_new(BioConfig(width=32,capacity=128,initial=32,seed=73,environment=4,hazards=0));check('wifi_world_snapshot',len(frame['view']['grid'])==1024 and frame['view']['metadata']['population']==32)
                organism=frame['view']['organisms'][0];check('wifi_organism_inspection',s.call('BIO_INSPECT '+str(organism['id']))['id']==organism['id'])
                for refresh in [0,.5,2]:
                    s.bio_new(BioConfig(width=32,capacity=128,initial=32,seed=73,environment=4,hazards=0,rate=40));s.call('BIO_RUN 40');before=s.call('BIO_STATUS');start=time.monotonic();next_frame=start;frames=[]
                    while time.monotonic()-start<6:
                        if refresh and time.monotonic()>=next_frame:
                            view=s.bio_frame()['view'];frames.append({'seconds':view['transfer_seconds'],'bytes':view['transfer_bytes'],'mode':view['metadata']['mode']});next_frame+=1/refresh
                        else:time.sleep(.025)
                    s.call('BIO_PAUSE');after=s.call('BIO_STATUS');seconds=time.monotonic()-start;result['refresh'].append({'transport':'TCP','requested_refresh_hz':refresh,'seconds':seconds,'frames':frames,'observed_tps':(after['tick']-before['tick'])/seconds,'stats':after});check('wifi_visualization_simulation_progress',after['tick']>before['tick']);result['samples'].append({'stage':'tcp_bio','heap':after['heap'],'largest':after['largest'],**u.call('STATUS')})
                s.call('BIO_RUN 40')
                for width in [32,64,96,128]:
                    image=s.pixel_generate(PixelConfig(category=28,width=width,seed=65,complexity=8));export_image(image,D/f'device-tcp-{width}.png');result['images'].append(image['metadata']);check('wifi_pixel_transfer_integrity',len(image['pixels'])==width*width);result['samples'].append({'stage':'tcp_pixel_'+str(width),**u.call('STATUS')})
                s.call('BIO_PAUSE');prior=s.call('BIO_STATUS')['crc'];r=tcp.request('BIO_NEW 128,1024,768,42,4,60,64,8,0,40');check('unsafe_maximum_concurrency_rejected',r['code']=='E_RESOURCE',r['data']);check('concurrency_rejection_keeps_world',s.call('BIO_STATUS')['crc']==prior)
                # The RAM view is session-owned, even for another trusted USB client.
                info=s.call('PIX_VIEW');check('usb_cannot_steal_tcp_view',usb.request('ASSET_CANCEL '+str(info['id']))['code']=='E_TRANSFER');tcp.close();tcp=None;time.sleep(.4);tcp=connection();s=Studio(tcp);check('tcp_disconnect_view_cleanup',s.pixel_generate(PixelConfig(width=32))['metadata']['origin']=='ESP32')
                v=FileVault(tcp);namespace='/p04-wireless';check('wifi_fixture_namespace_new',not v.exists(namespace));v.call('FV_MKDIR '+namespace);local=D/'fixture.bin';local.write_bytes(bytes((i*7)%256 for i in range(1024)));out=D/'download.bin';uploaded=v.upload(local,namespace+'/radio.bin');downloaded=v.download(namespace+'/radio.bin',out,True);check('filevault_with_creative_wifi',uploaded['sha256']==downloaded['sha256'])
                v.call('FV_DELETE '+namespace+'/radio.bin');v.call('FV_DELETE '+namespace)
                s.call('STOP pixelforge')
                for width,capacity in [(128,1024),(96,512),(64,256)]:
                    try:
                        frame=s.bio_new(BioConfig(width=width,capacity=capacity,initial=capacity//2,environment=4,regeneration=32));result['largest_wifi_world']={'width':width,'capacity':capacity,'stats':frame['stats'],'snapshot':frame['view']['metadata'],'transfer_seconds':frame['view']['transfer_seconds']};check('largest_wifi_world_tested',True,result['largest_wifi_world']);break
                    except ProtocolError as ex:
                        if ex.code!='E_RESOURCE':raise
                        result.setdefault('rejected_wifi_worlds',[]).append({'width':width,'capacity':capacity,'code':ex.code})
                        tcp.request('STOP biosim')
                tcp.close();tcp=None
            check('original_pc_network_restored',result.get('original_network_restored') and result.get('temporary_profile_removed'))
            check('no_watchdog_during_wifi_workloads',u.call('STATUS')['boots']==boot and not u.call('STATUS')['safe_mode'])
            check('credentials_preserved',hashlib.sha256((u.call('NETKEY')['token']+u.call('NETKEY')['password']).encode()).hexdigest()==key_digest)
        except Exception as ex:result['error']=repr(ex);save();raise
        finally:
            if tcp:tcp.close()
            for app in ['wifi','biosim','pixelforge']:usb.request('STOP '+app)
            result['final']=u.call('STATUS');usb.close();save()
if __name__=='__main__':main()
