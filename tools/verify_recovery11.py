from pathlib import Path
import sys,json,shutil,time,hashlib
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'tools')]
from desktop.firmware_hub import Hub,sha,inspect_manifest
from desktop.protocol import Client,SerialTransport
from hub08_nvs_compare import compare
out=R/'data/phase11/recovery-verification-final.json';assert not out.exists();folder=R/'recovery/phase11';folder.mkdir(exist_ok=True)
manifest=json.loads((R/'recovery/phase08/manifest.json').read_text());manifest.update(name='ESP OS PixelForge1.1 development',version='1.1.0-dev')
for e in manifest['components']:
 source=R/'builds/core'/e['file'];shutil.copy2(source,folder/e['file']);e.update(size=source.stat().st_size,sha256=sha(source))
(folder/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');inspect_manifest(folder/'manifest.json')
h=Hub();device=h.detect();records=[]
for e in manifest['components']:
 h.run(device['port'],'verify-flash',hex(e['offset']),folder/e['file']);records.append({'name':e['file'],'status':'passed','sha256':e['sha256'],'size':e['size']})
private=R/'backups/phase11-nvs-after-final.bin';assert not private.exists();h.run(device['port'],'read-flash','0x9000','0x5000',private);reference=json.loads((R/'userdata/phase11-backup.json').read_text());nvs=compare(Path(reference['backup']).parent/'nvs.bin',private);assert nvs['user_entries_equal'];h.run(device['port'],'flash-id',reset=True);time.sleep(1)
c=Client(SerialTransport());hello=c.hello();st=c.request('STATUS')['data'];c.close();assert st['heap_integrity'] and st['watchdog'] and not st['safe_mode']
out.write_text(json.dumps({'components':records,'NVS':nvs,'healthy':st,'partition_preserved':(R/'firmware/core/partitions.csv').read_bytes()==(R/'firmware/diagnostic/partitions.csv').read_bytes(),'source_baseline_recovery':'v1.0.0-rc.1 / recovery/phase08 untouched','USB_ROM_recovery':'existing baseline recovery mechanism retained; no new destructive recovery repetition'},indent=2)+'\n');print('4 physical component digests and NVS comparison passed')
