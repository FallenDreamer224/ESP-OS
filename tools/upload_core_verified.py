"""Verified app-component upload; preserves partitions and all data sectors."""
import argparse,hashlib,json,sys,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from hardware_diagnostic import detect_port
from project import run
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--label',required=True);args=parser.parse_args()
    if not args.label.isascii() or not args.label.replace('-','').isalnum() or len(args.label)>24:raise ValueError('Fresh short evidence label required')
    evidence=ROOT/'data/phase07';target=evidence/(args.label+'-upload.txt')
    if target.exists():raise RuntimeError('Preserve existing upload evidence')
    manifest=json.loads((ROOT/'builds/core/sha256.json').read_text());binary=ROOT/'builds/core/core.ino.bin';config=json.loads((ROOT/'configs/core.json').read_text())
    if hashlib.sha256(binary.read_bytes()).hexdigest()!=manifest[binary.name] or binary.stat().st_size>config['application_max_bytes']:raise RuntimeError('Unverified/oversized application')
    prior=json.loads((ROOT/'data/phase06/artifacts.json').read_text())['binaries']
    for name in ['core.ino.partitions.bin','core.ino.bootloader.bin','boot_app0.bin']:
        if hashlib.sha256((ROOT/'builds/core'/name).read_bytes()).hexdigest()!=prior[name]:raise RuntimeError('Boot/partition components differ; use the separately reviewed full installer')
    shutil.copy2(ROOT/'logs/core-compile.txt',evidence/(args.label+'-compile.txt'));shutil.copy2(ROOT/'builds/core/sha256.json',evidence/(args.label+'-binaries.json'))
    log='phase07-'+args.label+'-upload.txt'
    run([sys.executable,'-m','esptool','--chip','esp32','--port',detect_port(),'--baud','460800','write-flash','--flash-mode','dio','--flash-freq','40m','--flash-size','4MB','0x10000',binary],log)
    shutil.copy2(ROOT/'logs'/log,target)
if __name__=='__main__':main()
