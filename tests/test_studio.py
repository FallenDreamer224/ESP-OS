"""Host format/error tests; these do not establish device engine correctness."""
from dataclasses import asdict
import base64,zlib
import pytest
from PIL import Image
from desktop.studio import BioConfig,PixelConfig,Studio,indexed_image,export_sheet
from desktop.protocol import ProtocolError

@pytest.mark.parametrize('changes',[{'width':129},{'capacity':1025},{'initial':129},{'seed':-1},{'environment':7},{'mutation':1001},{'regeneration':65},{'food':16},{'hazards':101},{'rate':0},{'width':True}])
def test_bio_configuration_bounds(changes):
    with pytest.raises(ValueError):BioConfig(**{**asdict(BioConfig()),**changes}).wire()

@pytest.mark.parametrize('changes',[{'category':33},{'width':12},{'colors':1},{'preset':6},{'symmetry':4},{'noise':101},{'complexity':0},{'detail':17},{'transparent':2},{'seed':0x100000000}])
def test_pixel_configuration_bounds(changes):
    with pytest.raises(ValueError):PixelConfig(**{**asdict(PixelConfig()),**changes}).wire()

class AssetClient:
    def __init__(self,corrupt=False):self.calls=[];self.corrupt=corrupt
    def request(self,command):
        self.calls.append(command)
        if command.startswith('ASSET_READ'):
            block=b'abcd';return {'ok':True,'data':{'id':5,'offset':0,'length':4,'crc':zlib.crc32(block)+(1 if self.corrupt else 0),'b64':base64.b64encode(block).decode()}}
        return {'ok':True,'data':{}}

def test_asset_crc_failure_cancels_owned_transfer():
    client=AssetClient(True);studio=Studio(client)
    with pytest.raises(ProtocolError,match='E_CRC'):studio.asset({'id':5,'size':4,'chunk':4,'crc':zlib.crc32(b'abcd'),'kind':'pixel'})
    assert client.calls[-1]=='ASSET_CANCEL 5'

def test_asset_success_completes_after_digest_check():
    client=AssetClient();data,_=Studio(client).asset({'id':5,'size':4,'chunk':4,'crc':zlib.crc32(b'abcd'),'kind':'pixel'})
    assert data==b'abcd' and client.calls[-1].startswith('ASSET_END 5 ')

def test_cancelled_asset_does_not_request_data():
    client=AssetClient()
    with pytest.raises(ProtocolError,match='E_CANCELLED'):Studio(client,cancel=lambda:True).asset({'id':5,'size':4,'chunk':4,'crc':0,'kind':'pixel'})
    assert client.calls==['ASSET_CANCEL 5']

def fixture_frame():
    return {'pixels':bytes([0,1])*32,'palette':bytes.fromhex('112233aabbcc'),'metadata':{'parameters':asdict(PixelConfig(width=8,colors=2))}}

def test_indexed_export_preserves_palette_and_transparency(tmp_path):
    frame=fixture_frame();image=indexed_image(frame);path=tmp_path/'test.png';image.save(path)
    with Image.open(path) as read:
        assert read.tobytes()==frame['pixels'] and read.info['transparency']==0
        assert bytes(read.getpalette()[:6])==frame['palette']

def test_sheet_uses_original_pixels(tmp_path):
    frame=fixture_frame();path=tmp_path/'sheet.png';export_sheet([frame,frame],path,2)
    with Image.open(path) as read:
        assert read.size==(16,8)
        assert read.crop((0,0,8,8)).tobytes()==indexed_image(frame).convert('RGBA').tobytes()

def test_export_rejects_invalid_palette_index():
    frame=fixture_frame();frame['pixels']=bytes([3])*64
    with pytest.raises(ValueError):indexed_image(frame)
