"""Explicit app0-only Studio20 development install after a verified private snapshot."""
from pathlib import Path
import sys,json,shutil,time
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from desktop.firmware_hub import Hub,sha,inspect_manifest
from desktop.protocol import Client,SerialTransport
label=sys.argv[1];assert label.isascii() and label.isalnum()
out=R/'data/phase20'/('install-'+label+'.json');assert not out.exists()
reference=json.loads((R/'userdata/phase20-backup.json').read_text(encoding='utf-8'));private=Path(reference['backup']);snapshot=json.loads(private.read_text(encoding='utf-8'));assert snapshot['verified']
for entry in snapshot['components']:assert sha(private.parent/entry['file'])==entry['sha256']
folder=R/'builds/studio20'/label;folder.mkdir(parents=True,exist_ok=False)
m=json.loads((R/'recovery/phase11/manifest.json').read_text(encoding='utf-8'));m.update(name='ESP OS PixelForge Studio20 development',version='2.0.0-dev')
for e in m['components']:
 source=R/'builds/core'/e['file'];shutil.copy2(source,folder/e['file']);e.update(size=source.stat().st_size,sha256=sha(source))
(folder/'manifest.json').write_text(json.dumps(m,indent=2),encoding='utf-8');inspect_manifest(folder/'manifest.json')
h=Hub();device=h.detect();assert device['mac']==snapshot['device']['mac']
# Refresh all affected regions inside this transaction; no intervening application boot.
private=Path(h.backup(device));snapshot=json.loads(private.read_text(encoding='utf-8'));(R/'userdata/phase20-latest-backup.json').write_text(json.dumps({'backup':str(private)}),encoding='utf-8')
old=json.loads((R/'recovery/phase11/manifest.json').read_text(encoding='utf-8'))
for entry in old['components']:
 if entry['offset']!=0x10000:
  assert sha(folder/entry['file'])==entry['sha256'];h.run(device['port'],'verify-flash',hex(entry['offset']),folder/entry['file'])
app=folder/'core.ino.bin';assert 0<app.stat().st_size<=1900544
h.run(device['port'],'write-flash','--flash-mode','dio','--flash-freq','40m','--flash-size','4MB','0x10000',app)
h.run(device['port'],'verify-flash','0x10000',app)
for entry in snapshot['components']:
 if entry['file'] in ['nvs.bin','littlefs.bin']:h.run(device['port'],'verify-flash',hex(entry['offset']),private.parent/entry['file'])
h.run(device['port'],'flash-id',reset=True);time.sleep(1)
c=Client(SerialTransport());hello=c.hello();s=c.request('STATUS')['data'];apps=c.request('APPS')['data'];c.close()
assert hello['firmware']=='2.0.0-dev' and 'pixel_rle8' in hello['capabilities'] and s['heap_integrity'] and s['watchdog'] and not s['safe_mode']
record={'role':__doc__,'private_snapshot_verified':True,'protected_components_verified':True,'NVS_LittleFS_exact_before_boot':True,'component_manifest':m,'hello':hello,'healthy':s,'apps':apps,'source_sha256':{p.name:sha(p) for p in (R/'firmware/core').glob('pixel*.cpp')}}
out.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');shutil.copy2(R/'logs/core-compile.txt',out.parent/('compile-'+label+'.txt'))
print(json.dumps({'app_sha256':sha(app),'bytes':app.stat().st_size,'heap':s['heap'],'largest':s['largest'],'NVS_LittleFS_exact_before_boot':True}))
