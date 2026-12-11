"""Read-only current component/data validation and healthy boot; never flashes."""
from pathlib import Path
import sys,json,time
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'tools')]
from desktop.firmware_hub import Hub,sha
from desktop.protocol import Client,SerialTransport
from hub08_nvs_compare import compare
label=sys.argv[1];assert label.isalnum();folder=R/'builds/studio20'/label;out=R/'data/phase20'/('verify-'+label+'.json');assert not out.exists()
m=json.loads((folder/'manifest.json').read_text(encoding='utf-8'));record={'role':__doc__,'components':[]}
def save():out.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
save();h=Hub();d=h.detect();private=Path(json.loads((R/'userdata/phase20-backup.json').read_text(encoding='utf-8'))['backup']);snapshot=json.loads(private.read_text(encoding='utf-8'));assert d['mac']==snapshot['device']['mac']
try:
 for e in m['components']:
  assert sha(folder/e['file'])==e['sha256'];h.run(d['port'],'verify-flash',hex(e['offset']),folder/e['file']);record['components'].append({'file':e['file'],'sha256':e['sha256'],'status':'passed'});save()
 post=R/'backups'/('phase20-nvs-'+label+'.bin');assert not post.exists();h.run(d['port'],'read-flash','0x9000','0x5000',post);record['NVS']=compare(private.parent/'nvs.bin',post);assert record['NVS']['user_entries_equal']
 record['LittleFS_raw_comparison']='Not repeated after owned FileVault fixtures: COW metadata may legitimately differ; compare paths and SHA256 after boot instead';save()
finally:h.run(d['port'],'flash-id',reset=True)
time.sleep(1);c=Client(SerialTransport());c.hello();record['hello']=c.handshake;record['healthy']=c.request('STATUS')['data'];record['apps']=c.request('APPS')['data']
from desktop.studio import Studio
from desktop.filevault import FileVault
s=Studio(c);s.start('filevault');v=FileVault(c);directories,files=v.walk();before=json.loads((R/'userdata/phase20-preservation.json').read_text(encoding='utf-8'));record['FileVault_preservation']={'directories_equal':set(directories)==set(before['directories']),'file_paths_equal':set(files)==set(before['files']),'hashes_equal':all(v.stat(p)['sha256']==value['sha256'] for p,value in before['files'].items()),'files':len(files)};assert all(value for key,value in record['FileVault_preservation'].items());s.call('STOP filevault');c.close();assert record['healthy']['heap_integrity'] and record['healthy']['watchdog'] and not record['healthy']['safe_mode'];save();print(json.dumps({'physical_components':len(record['components']),'NVS':record['NVS'],'FileVault_preservation':record['FileVault_preservation'],'firmware':c.handshake['firmware']}))
