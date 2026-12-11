from dataclasses import asdict,replace
import json,zlib,struct
import pytest
from PIL import Image
from desktop.advanced import AdvancedConfig,image,export

def test_packet_tokens_fit_legacy_parser():
 for p in [AdvancedConfig(),AdvancedConfig(width=256,height=256,x=128,y=128,bw=128,bh=128,structure=0xffffffff,materialSeed=0xffffffff,decor=0xffffffff,background=0xffffff,edge=0xffffff,accent=0xffffff,lightColor=0xffffff)]:
  a,b=p.wire().split();assert len(a)<=80 and len(b)<=129 and len('4294967295 PIX_ADV '+p.wire())<=192
  assert p.crc()==zlib.crc32(struct.pack('<31I',*asdict(p).values()))

@pytest.mark.parametrize('change',[{'x':0xffffffff},{'width':1024},{'bw':129},{'height':0},{'kind':30},{'material':21},{'quality':4},{'detail':101},{'outline':3},{'seed':1},{'transparent':2}])
def test_invalid_controls_rejected(change):
 with pytest.raises((ValueError,TypeError)):replace(AdvancedConfig(),**change).wire()

def test_rectangular_export_exact_alpha_and_metadata(tmp_path):
 p=AdvancedConfig(width=64,height=32,bw=64,bh=32,kind=5)
 pixels=bytes([0,1,106,2])*512;palette=bytes(range(128))*3
 f={'pixels':pixels,'palette':palette,'metadata':{'parameters':asdict(p),'origin':'ESP32','sha256':'fixture'}}
 im=image(f);assert im.size==(64,32) and im.convert('RGBA').getpixel((0,0))[3]==0
 out=tmp_path/'atlas.png';export([f,f],out,'Godot');restored=Image.open(out).convert('RGBA');assert restored.crop((0,0,64,32)).tobytes()==im.convert('RGBA').tobytes()
 meta=json.loads(out.with_suffix('.json').read_text());assert meta['sprites'][1]['rect']==[64,0,64,32] and meta['sprites'][0]['pivot']==[32,32]
