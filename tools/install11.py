"""App0-only development update after a fresh verified private recovery snapshot."""
from pathlib import Path
import json,hashlib,sys,time,shutil
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from desktop.firmware_hub import Hub,sha
from desktop.protocol import Client,SerialTransport
label=sys.argv[1] if len(sys.argv)>1 else 'upload11a';assert label.isalnum();out=R/'data/phase11'/(label+'.json');assert not out.exists();reference=json.loads((R/'userdata/phase11-backup.json').read_text());backup=Path(reference['backup']);m=json.loads(backup.read_text());assert m['verified']
for c in m['components']:assert sha(backup.parent/c['file'])==c['sha256']
h=Hub();device=h.detect();assert device['mac']==m['device']['mac'];b=R/'builds/core';public=json.loads((R/'recovery/phase08/manifest.json').read_text())
for c in public['components']:
 if c['offset']==65536:continue
 assert sha(b/c['file'])==c['sha256'];h.run(device['port'],'verify-flash',hex(c['offset']),b/c['file'])
app=b/'core.ino.bin';assert app.stat().st_size<=1900544
h.run(device['port'],'write-flash','--flash-mode','dio','--flash-freq','40m','--flash-size','4MB','0x10000',app)
h.run(device['port'],'verify-flash','0x10000',app);h.run(device['port'],'flash-id',reset=True);time.sleep(1)
c=Client(SerialTransport());hello=c.hello();s=c.request('STATUS')['data'];c.close();assert hello['firmware']=='1.1.0-dev' and s['heap_integrity'] and not s['safe_mode']
record={'role':__doc__,'private_backup_verified':True,'app_sha256':sha(app),'bytes':app.stat().st_size,'protected_components_verified':True,'healthy_boot':s};out.write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
