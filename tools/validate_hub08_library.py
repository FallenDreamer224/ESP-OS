"""New library import/export and no-write preflight checks; no serial access."""
from pathlib import Path
import sys,json,uuid
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from desktop.firmware_hub import Hub,inspect_manifest,sha
label=sys.argv[1];assert label.isascii() and label.isalnum() and len(label)<=24
target=ROOT/'data/phase08'/(label+'-preflight.json');assert not target.exists()
tests=[]
def check(name,ok):tests.append({'name':name,'status':'passed' if ok else 'failed'});assert ok,name
hub=Hub();source=ROOT/'userdata/firmware-hub/library/repair071b/manifest.json';package=hub.import_package(source);m=inspect_manifest(package)
check('imported_manifest_revalidated',m['version']=='0.7.1' and len(m['components'])==4)
destination=ROOT/'userdata/firmware-hub/exports'/uuid.uuid4().hex
hub.export_package(package,destination);e=inspect_manifest(destination/'manifest.json')
check('export_hashes_equal_import',[(c['offset'],c['sha256']) for c in m['components']]==[(c['offset'],c['sha256']) for c in e['components']])
called=[]
def forbidden(*args,**kwargs):called.append(True);raise AssertionError('Serial access must never start for invalid package')
hub.detect=forbidden
for label,change in [('incompatible_chip',{'chip':'esp32s3'}),('unknown_layout',{'layout':'unreviewed'})]:
 bad=json.loads(Path(package).read_text());bad.update(change);path=Path(package).parent/(label+'.json');path.write_text(json.dumps(bad))
 rejected=False
 try:hub.install(path,{'port':'COM5','mac':'b4:bf:e9:e7:f6:8c'})
 except ValueError:rejected=True
 check(label+'_rejected_before_serial_access',rejected and not called)
bad=json.loads(Path(package).read_text());bad['components'][0]['sha256']='0'*64;path=Path(package).parent/'corrupt.json';path.write_text(json.dumps(bad));rejected=False
try:hub.install(path,{'port':'COM5','mac':'b4:bf:e9:e7:f6:8c'})
except ValueError:rejected=True
check('corrupt_hash_rejected_before_serial_access',rejected and not called)
result={'scope':__doc__,'tests':tests,'serial_calls':len(called),'source_image_sha256':next(c['sha256'] for c in m['components'] if c['offset']==0x10000)}
target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,indent=2))
