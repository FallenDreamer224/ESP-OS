import pytest,zlib
from desktop.pixel_transfer import decode_crop
from desktop.protocol import ProtocolError

def info(raw, encoding='rle8-v1'):
    return {'decoded_size':len(raw),'decoded_crc':zlib.crc32(raw),'encoding':encoding}

def test_decode_and_raw_fallback():
    raw=bytes([0])*255+bytes([12])*17
    assert decode_crop(bytes([255,0,17,12]),info(raw),len(raw))==raw
    assert decode_crop(bytes(range(128)),info(bytes(range(128)),'raw8'),128)==bytes(range(128))

@pytest.mark.parametrize('payload,size',[(b'\0\1',8),(b'\x09\x01',8),(b'\x07\x01',8),(b'\x08\x80',8),(b'\x08',8),(b'',8)])
def test_malformed_and_expansion_bounds(payload,size):
    with pytest.raises(ProtocolError):decode_crop(payload,info(bytes(size)),size)

def test_crc_and_unnegotiated_data_rejected():
    with pytest.raises(ProtocolError):decode_crop(b'\x08\x01',info(bytes(8)),8)
    with pytest.raises(ProtocolError):decode_crop(bytes(8),info(bytes(8),'unknown'),8)
    with pytest.raises(ProtocolError):decode_crop(b'',info(b''),1<<30)


def test_malformed_whole_image_rejected_before_host_allocation(monkeypatch):
    import desktop.advanced as advanced
    from dataclasses import replace
    def forbidden(*args):raise AssertionError('Allocation occurred before validation')
    monkeypatch.setattr(advanced,'bytearray',forbidden,raising=False)
    with pytest.raises(ValueError):advanced.assemble(None,replace(advanced.AdvancedConfig(),width=1<<30,height=1<<30))

def test_malformed_export_rejected_before_atlas_allocation(monkeypatch,tmp_path):
    import desktop.advanced as advanced
    def forbidden(*args):raise AssertionError('Atlas allocation occurred before validation')
    monkeypatch.setattr(advanced.Image,'new',forbidden)
    frame={'pixels':b'', 'palette':bytes(384),'metadata':{'parameters':{'width':1<<30,'height':1<<30}}}
    with pytest.raises(ValueError):advanced.export([frame],tmp_path/'bad.png')
