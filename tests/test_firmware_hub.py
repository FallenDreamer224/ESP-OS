from pathlib import Path
import copy,json,shutil
import pytest
from desktop.firmware_hub import inspect_manifest,ROOT

@pytest.fixture
def package(tmp_path):
 src=ROOT/'recovery/phase06'
 import hashlib
 parts=[]
 for name,off in [('core.ino.bin',0x10000),('core.ino.bootloader.bin',0x1000),('core.ino.partitions.bin',0x8000),('boot_app0.bin',0xe000)]:
  shutil.copy2(src/name,tmp_path/name);p=tmp_path/name
  parts.append({'file':name,'offset':off,'size':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 path=tmp_path/'manifest.json';path.write_text(json.dumps({'schema':1,'version':'unit-fixture','chip':'esp32','flash_bytes':4194304,'layout':'esp-os-4m-v1','kind':'esp-os','components':parts}))
 return path

def test_preserved_reference_package(package):
 m=inspect_manifest(package)
 assert m['version']=='unit-fixture' and len(m['components'])==4

@pytest.mark.parametrize('change',[{'chip':'esp32s3'},{'layout':'unknown'},{'flash_bytes':8388608},{'kind':'script'}])
def test_reject_compatibility(package,change):
 m=json.loads(package.read_text());m.update(change);package.write_text(json.dumps(m))
 with pytest.raises(ValueError):inspect_manifest(package)

@pytest.mark.parametrize('field,value',[('offset',0),('size',1900545),('sha256','0'*64),('file','../escape.bin')])
def test_reject_component(package,field,value):
 m=json.loads(package.read_text());m['components'][0][field]=value;package.write_text(json.dumps(m))
 with pytest.raises(ValueError):inspect_manifest(package)

def test_duplicate_sector(package):
 m=json.loads(package.read_text());m['components']=[m['components'][0],m['components'][0]];package.write_text(json.dumps(m))
 with pytest.raises(ValueError,match='Overlapping'):inspect_manifest(package)

def test_corrupt_binary(package):
 m=json.loads(package.read_text());p=package.parent/m['components'][0]['file'];b=bytearray(p.read_bytes());b[100]^=1;p.write_bytes(b)
 with pytest.raises(ValueError,match='hash'):inspect_manifest(package)
