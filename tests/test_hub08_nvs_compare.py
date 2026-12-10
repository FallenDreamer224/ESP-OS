"""Guard the acceptance exception: boot metadata may change; user entries may not."""
import struct,zlib,sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from hub08_nvs_compare import compare

def image(path,boots=124,floor=65536,token=100,namespace='esp-os-core'):
 page=bytearray(b'\xff'*4096);page[:8]=struct.pack('<II',0xfffffffe,0)
 rows=[(0,namespace,1,1),(1,'boots',4,boots),(1,'floor',4,floor),(1,'token',4,token)]
 bitmap=(1<<256)-1
 for i,(ns,key,kind,value) in enumerate(rows):
  entry=bytearray(b'\xff'*32);entry[:4]=bytes([ns,kind,1,255]);entry[8:24]=key.encode().ljust(16,b'\0');entry[24:24+(1 if kind==1 else 4)]=value.to_bytes(1 if kind==1 else 4,'little')
  entry[4:8]=struct.pack('<I',zlib.crc32(entry[:4]+entry[8:],0xffffffff));page[64+i*32:96+i*32]=entry;bitmap&=~(3<<(i*2));bitmap|=2<<(i*2)
 page[32:64]=bitmap.to_bytes(32,'little');path.write_bytes(page+b'\xff'*16384)

@pytest.mark.parametrize('change,accepted',[({},True),({'boots':125},True),({'floor':70000},False),({'token':101},False)])
def test_user_entries_cannot_be_ignored(tmp_path,change,accepted):
 a=tmp_path/'a.bin';b=tmp_path/'b.bin';image(a);image(b,**change)
 assert compare(a,b)['user_entries_equal'] is accepted

def test_changed_namespace_rejected(tmp_path):
 a=tmp_path/'a.bin';b=tmp_path/'b.bin';image(a);image(b,namespace='other')
 with pytest.raises(ValueError,match='namespace'):compare(a,b)

def test_bad_entry_crc_rejected(tmp_path):
 a=tmp_path/'a.bin';b=tmp_path/'b.bin';image(a);image(b);raw=bytearray(b.read_bytes());raw[64+24]^=1;b.write_bytes(raw)
 with pytest.raises(ValueError,match='CRC'):compare(a,b)
