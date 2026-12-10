"""Production build/upload; unchanged Phase 0.1 partition map, no data migration."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from hardware_diagnostic import detect_port
from project import ROOT, run

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['build','upload']);p.add_argument('--port')
    args=p.parse_args()
    config=json.loads((ROOT/'configs/core.json').read_text())
    cli=Path(os.environ['LOCALAPPDATA'])/'Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe'
    build=ROOT/'builds/core';sketch=ROOT/'firmware/core'
    assert (sketch/'partitions.csv').read_bytes()==(ROOT/'firmware/diagnostic/partitions.csv').read_bytes(),'Partition migration is not authorized by this installer'
    if args.action=='build':
        from generate_remote_assets import generate
        generate()
        versions=json.loads(subprocess.check_output([str(cli),'core','list','--format','json'],text=True))
        assert any(v['id']=='esp32:esp32' and v.get('installed_version')=='4.0.0' for v in versions['platforms'])
        cache=build/'compiler-cache.json'
        try:
            temporary=Path(json.loads(cache.read_text())['path'])
            assert temporary.parent.resolve()==Path(tempfile.gettempdir()).resolve() and temporary.name.startswith('esp-os-core-')
        except (OSError,ValueError,KeyError,AssertionError):
            temporary=Path(tempfile.mkdtemp(prefix='esp-os-core-'))
        temporary.mkdir(exist_ok=True)
        build.mkdir(parents=True,exist_ok=True)
        cache.write_text(json.dumps({'path':str(temporary)}))
        run([cli,'compile','--fqbn',config['fqbn'],'--build-property',f"upload.maximum_size={config['application_max_bytes']}",'--build-path',temporary,sketch],'core-compile.txt')
        for f in temporary.iterdir():
            if f.is_file():shutil.copy2(f,build/f.name)
        assert (build/'core.ino.bin').stat().st_size<=config['application_max_bytes']
        hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in build.glob('*.bin') if not f.name.endswith('_flashed.bin')}
        (build/'sha256.json').write_text(json.dumps(hashes,indent=2))
    else:
        run([cli,'upload','--fqbn',config['fqbn'],'--port',args.port or detect_port(),'--input-dir',build,sketch],'core-upload.txt')

if __name__=='__main__':main()
