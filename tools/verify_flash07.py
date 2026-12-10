"""Read-only physical component verification; never erases or changes partitions."""
import argparse,hashlib,json,sys,time
from pathlib import Path
from hardware_diagnostic import detect_port
from project import ROOT,run
from validate_core import connect
from desktop.studio import Studio

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--label',default='flash-verification');parser.add_argument('--expected-firmware',default='0.7.1');args=parser.parse_args()
    if not args.label.isascii() or not args.label.replace('-','').isalnum() or len(args.label)>32:raise ValueError('Fresh short label required')
    d=ROOT/'data/phase07';target=d/(args.label+'.json')
    if target.exists():raise RuntimeError('Preserve existing verification evidence before a rerun')
    expected=json.loads((ROOT/'builds/core/sha256.json').read_text());result={'tests':[],'components':[],'build':expected,'expected_firmware':args.expected_firmware};port=detect_port()
    # One ROM/stub session verifies all components, avoiding four rapid boot
    # interruptions while NVS startup bookkeeping may still be committing.
    pairs=[]
    for filename,offset in [('boot_app0.bin','0xe000'),('core.ino.bin','0x10000'),('core.ino.partitions.bin','0x8000'),('core.ino.bootloader.bin','0x1000')]:
        path=ROOT/'builds/core'/filename;sha=hashlib.sha256(path.read_bytes()).hexdigest()
        if expected[filename]!=sha:raise RuntimeError('Local binary drift: '+filename)
        pairs.extend([offset,path]);result['components'].append({'name':filename,'offset':offset,'bytes':path.stat().st_size,'sha256':sha,'log':'phase07-'+args.label+'-components.txt'})
    run([sys.executable,'-m','esptool','--chip','esp32','--port',port,'--baud','460800','verify-flash',*pairs],'phase07-'+args.label+'-components.txt')
    result['tests'].extend({'name':'physical_'+part['name']+'_matches','status':'passed'} for part in result['components']);target.write_text(json.dumps(result,indent=2))
    time.sleep(1)
    with (d/(args.label+'-boot.jsonl')).open('w') as e:
        c=connect(e);s=Studio(c)
        try:
            idle=s.call('STATUS');result['after']=idle
            result['tests'].append({'name':'verified_binary_boots_healthy','status':'passed' if idle['firmware']==args.expected_firmware and idle['heap_integrity'] and idle['watchdog'] and not idle['safe_mode'] else 'failed'})
        finally:c.close()
    target.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return int(any(t['status']=='failed' for t in result['tests']))
if __name__=='__main__':sys.exit(main())
