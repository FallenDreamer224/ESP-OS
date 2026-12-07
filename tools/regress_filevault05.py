"""Physical FileVault acceptance, deterministic hashes and measured USB throughput."""
from collections import Counter
import argparse,hashlib,json,sys,time,zipfile,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from desktop.filevault import FileVault,remote_path,verify_backup
from desktop.protocol import ProtocolError
from validate_core import connect
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'data/phase05/vault-release'
def fixture(path,size):
    block=bytes((i*17+31)%256 for i in range(256))
    with path.open('wb') as f:
        while size:n=min(size,len(block));f.write(block[:n]);size-=n
def main():
    global DATA
    parser=argparse.ArgumentParser();parser.add_argument('--label',default='vault-release');args=parser.parse_args()
    if not args.label.isascii() or not args.label.replace('-','').isalnum() or len(args.label)>16:raise ValueError('Short ASCII label required')
    DATA=ROOT/'data/phase05'/args.label
    if (DATA/'filevault.json').exists():raise RuntimeError('Fresh evidence label required')
    namespace='/fv05-'+args.label
    DATA.mkdir(exist_ok=True);result={'tests':[],'transfers':[],'samples':[],'payload_uploaded':0,'build':json.loads((ROOT/'builds/core/sha256.json').read_text())};path=DATA/'filevault.json'
    def save():path.write_text(json.dumps(result,indent=2),encoding='utf-8')
    last_progress=0
    def progress(update):
        nonlocal last_progress
        if time.monotonic()-last_progress>1:
            result['samples'].append({'stage':'USB_'+update['direction'],'offset':update['done'],**c.request('STATUS')['data'],'transfer':c.request('FV_STATUS')['data']});save();last_progress=time.monotonic()
    def check(name,ok,detail=''):
        result['tests'].append({'name':name,'status':'passed' if ok else 'failed','detail':detail});save();print(('PASS ' if ok else 'FAIL ')+name+' '+str(detail),flush=True)
        if not ok:raise AssertionError(name)
    with (DATA/'filevault.jsonl').open('w',encoding='utf-8') as log:
        c=connect(log);v=FileVault(c,progress=progress)
        def req(command,code='OK'):
            r=c.request(command);check(command.split()[0],r['code']==code,r['code']);return r['data']
        def sample(stage):result['samples'].append({'stage':stage,**v.call('STATUS')});save()
        def upload(local,remote,replace=False):
            r=v.upload(local,remote,replace);result['payload_uploaded']+=r['size'];result['transfers'].append({'transport':'USB','direction':'upload',**r});save();return r
        def download(remote,local):
            r=v.download(remote,local,True);result['transfers'].append({'transport':'USB','direction':'download',**r});save();return r
        try:
            sample('idle');r=c.request('START filevault');check('filevault_available',r['code'] in ['OK','E_STATE']);sample('vault_active')
            if v.exists(namespace):raise RuntimeError('Acceptance namespace already exists; preserve/review it before rerunning')
            req(('FV_MKDIR '+namespace+''));req(('FV_MKDIR '+namespace+'/nested'));req(('FV_MKDIR '+namespace+'/nested/deep'))
            for p in ['/../escape','/%2e%2e/escape','/system/key','/diagnostic.txt','/.fv-stage.tmp','/bad%00name','/a//b','/a/%FF']:
                req('FV_STAT '+p,'E_PATH')
            req('FV_DELETE /','E_PROTECTED');req(('FV_MKDIR '+namespace+''),'E_EXISTS');req(('FV_DELETE '+namespace+''),'E_NOT_EMPTY')
            local=DATA/'fixture.bin';out=DATA/'download.bin'
            for cycle in range(50):
                size=[0,1,63,64,65,127,1024][cycle%7];fixture(local,size);target=namespace+'/nested/cycle.bin';r=upload(local,target)
                d=download(target,out);check('mixed_cycle_hash',r['sha256']==d['sha256'] and local.read_bytes()==out.read_bytes(),f'cycle={cycle+1} size={size}')
                req('FV_RENAME '+target+(' '+namespace+'/nested/renamed.bin'));req(('FV_DELETE '+namespace+'/nested/renamed.bin'))
                if not cycle%5:sample('mixed_cycle')
            fixture(local,1024);baseline=upload(local,namespace+'/persistent.bin');expected=baseline['sha256'];sample('after_50_cycles')
            check('duplicate_requires_confirmation',raises(lambda:v.upload(local,namespace+'/persistent.bin'),'E_EXISTS'))
            begin=req(('FV_PUT '+namespace+'/persistent.bin 128:')+hashlib.sha256(b'X'*128).hexdigest());tid=begin['id']
            req(f'FV_CHUNK {tid+1}:0:1:{zlib.crc32(b"X")} 58','E_TRANSFER');req(f'FV_CHUNK {tid}:1:1:{zlib.crc32(b"X")} 58','E_ORDER');req(f'FV_CHUNK {tid}:0:2:{zlib.crc32(b"X")} 58','E_LENGTH');req(f'FV_CHUNK {tid}:0:1:0 58','E_CRC');req(f'FV_CHUNK {tid}:0:1:1:2 58','E_INPUT')
            req(('FV_DELETE '+namespace+'/persistent.bin'),'E_BUSY');req('STOP filevault','E_BUSY');req('FS_CHECK','E_FS');req(f'FV_CANCEL {tid}');check('cancel_preserves_original',v.stat(namespace+'/persistent.bin')['sha256']==expected)
            begin=req(('FV_PUT '+namespace+'/persistent.bin 1:')+hashlib.sha256(b'X').hexdigest());tid=begin['id'];req(f'FV_CHUNK {tid}:0:1:{zlib.crc32(b"X")} 58');req(f'FV_END {tid} '+'0'*64,'E_HASH');check('hash_failure_preserves_original',v.stat(namespace+'/persistent.bin')['sha256']==expected)
            begin=req(('FV_PUT '+namespace+'/persistent.bin 100:')+'0'*64);c.close();c=connect(log);v=FileVault(c,progress=progress);check('interrupted_upload_cleanup',not v.call('FV_STATUS')['busy']);check('disconnect_preserves_original',v.stat(namespace+'/persistent.bin')['sha256']==expected)
            req(('FV_GET '+namespace+'/persistent.bin'));c.close();c=connect(log);v=FileVault(c,progress=progress);check('interrupted_download_cleanup',not v.call('FV_STATUS')['busy'])
            req(('FV_PUT '+namespace+'/persistent.bin 100:')+'0'*64);time.sleep(16);check('transfer_timeout_cleanup',not v.call('FV_STATUS')['busy'])
            req(('FV_PUT '+namespace+'/persistent.bin 100:')+'0'*64);req('RESTART');time.sleep(2);c.close();c=connect(log);v=FileVault(c,progress=progress);req('START filevault');check('restart_staging_cleanup',not v.call('FV_STATUS')['busy']);check('restart_preserves_file',v.stat(namespace+'/persistent.bin')['sha256']==expected)
            quota_before=v.call('FV_STATUS')['quota'];current_used=v.call('FV_STATUS')['user_bytes'];test_quota=max(4096,current_used);req('FV_QUOTA '+str(test_quota));fixture(local,test_quota-current_used+1);check('quota_rejection',raises(lambda:v.upload(local,namespace+'/too-big.bin'),'E_SPACE'));req('FV_QUOTA '+str(quota_before))
            fixture(local,98305);check('maximum_size_rejected',raises(lambda:v.upload(local,namespace+'/too-big.bin'),'E_SIZE'))
            req(('FV_PUT '+namespace+'/too-big.bin 98305:')+'0'*64,'E_VALUE')
            fixture(local,98304);large=upload(local,namespace+'/maximum.bin');sample('large_uploaded');check('maximum_size_integrity',download(namespace+'/maximum.bin',out)['sha256']==large['sha256']);sample('large_downloaded')
            t=v.call('STATUS');fill=max(0,min(95000,t['fs_total']-t['fs_used']-24576-8192))
            check('measured_near_full_budget',fill>0 or t['fs_total']-t['fs_used']<=32768,{'filler_bytes':fill,'allocated_bytes':t['fs_used']})
            if fill:fixture(local,fill);upload(local,namespace+'/fill.bin')
            sample('nearly_full');fixture(local,16384);check('near_full_rejection',raises(lambda:v.upload(local,namespace+'/overflow.bin'),'E_SPACE'));check('near_full_preserves_maximum',v.stat(namespace+'/maximum.bin')['sha256']==large['sha256'])
            if fill:req(('FV_DELETE '+namespace+'/fill.bin'))
            req(('FV_DELETE '+namespace+'/maximum.bin'))
            archive=DATA/'verified-backup.zip';manifest=v.backup(archive);check('backup_verified',verify_backup(archive)==manifest);req(('FV_DELETE '+namespace+'/persistent.bin'));plan=v.restore_plan(archive);check('restore_capacity_preview',plan['fits']);v.restore(archive,replace=True);check('restore_sha256',v.stat(namespace+'/persistent.bin')['sha256']==expected)
            corrupted=DATA/'corrupted-backup.zip'
            with zipfile.ZipFile(archive) as src,zipfile.ZipFile(corrupted,'w') as dst:
                for name in src.namelist():dst.writestr(name,b'corrupt' if name.startswith('files/') and not name.endswith('/') else src.read(name))
            check('corrupt_backup_rejected',raises(lambda:verify_backup(corrupted),'E_BACKUP'))
            begin=time.monotonic();iterations=0;fixture(local,256)
            while time.monotonic()-begin<120:
                upload(local,namespace+'/stability.bin',replace=iterations>0);d=download(namespace+'/stability.bin',out);check('sustained_integrity',d['sha256']==hashlib.sha256(local.read_bytes()).hexdigest());iterations+=1;sample('sustained');time.sleep(.5)
            result['sustained_seconds']=time.monotonic()-begin;result['sustained_transfers']=iterations*2
            req(('FV_DELETE '+namespace+'/stability.bin'));req((('FV_RENAME '+namespace+'/nested ')+namespace+'/renamed-folder'));req((('FV_RENAME '+namespace+'/renamed-folder ')+namespace+'/nested'))
            sample('final');check('allocator_integrity',all(s['heap_integrity'] for s in result['samples']));warm=[s['heap'] for s in result['samples'] if s['stage']=='mixed_cycle'];check('memory_recovery',max(warm)-min(warm)<4096,str(warm));save()
        except Exception as exc:result['error']=repr(exc);save();raise
        finally:c.close()
    print(dict(Counter(t['status'] for t in result['tests'])),flush=True)
def raises(function,code):
    try:function()
    except ProtocolError as exc:return exc.code==code
    return False
if __name__=='__main__':main()
