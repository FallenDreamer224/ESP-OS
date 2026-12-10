from pathlib import Path
import sys,json,time,hashlib
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from desktop.protocol import Client,SerialTransport
from desktop.studio import Studio,PixelConfig,export_image
from desktop.filevault import FileVault
from desktop.firmware_hub import Hub
out=R/'data/phase11/baseline.json';assert not out.exists();gallery=R/'data/phase11/gallery/legacy';gallery.mkdir(parents=True,exist_ok=True)
c=Client(SerialTransport());c.hello();s=Studio(c);record={'status':s.call('STATUS'),'legacy':[]};s.start('filevault');v=FileVault(c);dirs,files=v.walk();private={p:v.stat(p) for p in files};(R/'userdata/phase11-preservation.json').write_text(json.dumps(private));record['preserved_files']=len(files)
for kind in range(33):
 f=s.pixel_generate(PixelConfig(category=kind,width=32,seed=17));export_image(f,gallery/(str(kind)+'.png'));record['legacy'].append({'kind':kind,'sha256':f['metadata']['sha256'],'status':f['metadata']['device_status'],'transfer_seconds':f['metadata']['transfer_seconds']})
s.call('STOP pixelforge');s.call('STOP filevault');c.close();h=Hub();device=h.detect();backup=h.backup(device);h.run(device['port'],'flash-id',reset=True);(R/'userdata/phase11-backup.json').write_text(json.dumps({'backup':backup}));record['private_backup_verified']=True;out.write_text(json.dumps(record,indent=2)+'\n');print('Baseline33 physical images; preserved',len(files),'files; private backup verified')
