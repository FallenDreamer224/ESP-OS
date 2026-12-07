"""Read-only physical component verification; never erases or changes partitions."""
import hashlib,json,sys,time
from pathlib import Path
from hardware_diagnostic import detect_port
from project import ROOT,run
from validate_core import connect
from desktop.studio import Studio

def main():
    d=ROOT/'data/phase06';target=d/'flash-verification.json'
    if target.exists():raise RuntimeError('Preserve existing verification evidence before a rerun')
    expected=json.loads((ROOT/'builds/core/sha256.json').read_text());result={'tests':[],'components':[],'build':expected};port=detect_port()
    for filename,offset in [('boot_app0.bin','0xe000'),('core.ino.bin','0x10000'),('core.ino.partitions.bin','0x8000'),('core.ino.bootloader.bin','0x1000')]:
        path=ROOT/'builds/core'/filename;sha=hashlib.sha256(path.read_bytes()).hexdigest()
        if expected[filename]!=sha:raise RuntimeError('Local binary drift: '+filename)
        log='phase06-verify-'+filename+'.txt';run([sys.executable,'-m','esptool','--chip','esp32','--port',port,'--baud','460800','verify-flash',offset,path],log)
        result['components'].append({'name':filename,'offset':offset,'bytes':path.stat().st_size,'sha256':sha,'log':log});result['tests'].append({'name':'physical_'+filename+'_matches','status':'passed'})
        target.write_text(json.dumps(result,indent=2))
    time.sleep(1)
    with (d/'post-verify.jsonl').open('w') as e:
        c=connect(e);s=Studio(c)
        try:
            idle=s.call('STATUS');result['after']=idle
            result['tests'].append({'name':'verified_binary_boots_healthy','status':'passed' if idle['firmware']=='0.6.0' and idle['heap_integrity'] and idle['watchdog'] and not idle['safe_mode'] else 'failed'})
        finally:c.close()
    target.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return int(any(t['status']=='failed' for t in result['tests']))
if __name__=='__main__':sys.exit(main())
