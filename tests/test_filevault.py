import hashlib,json,zipfile
import pytest
from desktop.filevault import remote_path,verify_backup
from desktop.protocol import ProtocolError

@pytest.mark.parametrize('path',['relative','/../bad','/a//b','/.hidden','/system/key','/diagnostic.txt','/a/../../b','/a\\b','/é.txt','/a/'])
def test_invalid_user_paths(path):
    with pytest.raises(ProtocolError):remote_path(path)
def test_spaces_and_nested_names():assert remote_path('/art/my image.png')=='/art/my%20image.png'
def archive(path,data=b'data',sha=None,name='/file.bin'):
    manifest={'format':'esp-os-filevault','schema':1,'protocol':1,'directories':[],'files':[{'path':name,'size':len(data),'sha256':sha or hashlib.sha256(data).hexdigest()}]}
    with zipfile.ZipFile(path,'w') as z:z.writestr('manifest.json',json.dumps(manifest));z.writestr('files'+name,data)
def test_valid_backup(tmp_path):
    p=tmp_path/'good.zip';archive(p);assert verify_backup(p)['files'][0]['size']==4
def test_corrupted_backup_hash(tmp_path):
    p=tmp_path/'bad.zip';archive(p,sha='0'*64)
    with pytest.raises(ProtocolError,match='E_BACKUP'):verify_backup(p)
def test_unexpected_archive_entry(tmp_path):
    p=tmp_path/'bad.zip';archive(p)
    with zipfile.ZipFile(p,'a') as z:z.writestr('../escape','data')
    with pytest.raises(ProtocolError,match='E_BACKUP'):verify_backup(p)

class CapacityVault:
    def __init__(self,entries=0,free=262144,conflict=False):self.entries=entries;self.free=free;self.conflict=conflict
    def call(self,cmd):return {'quota':196608,'user_bytes':0} if cmd=='FV_STATUS' else {'fs_total':262144,'fs_used':262144-self.free}
    def walk(self):return ([f'/d{i}' for i in range(self.entries)],[])
    def exists(self,path):return {'directory':False,'size':0} if self.conflict else None

def directories_archive(path):
    with zipfile.ZipFile(path,'w') as z:z.writestr('manifest.json',json.dumps({'format':'esp-os-filevault','schema':1,'protocol':1,'directories':['/new'],'files':[]}))

def test_restore_preview_rejects_entry_exhaustion(tmp_path):
    from desktop.filevault import FileVault
    p=tmp_path/'good.zip';archive(p)
    assert not FileVault.restore_plan(CapacityVault(entries=64),p)['fits']

def test_restore_preview_checks_directory_type_before_mutation(tmp_path):
    from desktop.filevault import FileVault
    p=tmp_path/'dirs.zip';directories_archive(p)
    with pytest.raises(ProtocolError,match='E_TYPE'):FileVault.restore_plan(CapacityVault(conflict=True),p)

def test_restore_preview_reserves_directory_metadata(tmp_path):
    from desktop.filevault import FileVault
    p=tmp_path/'dirs.zip';directories_archive(p)
    assert not FileVault.restore_plan(CapacityVault(free=32767),p)['fits']
