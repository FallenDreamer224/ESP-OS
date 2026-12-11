"""Strict host decode for the explicit bounded PixelForge RLE8-v1 view."""
import zlib
from .protocol import ProtocolError

def decode_crop(payload, info, expected):
    if type(expected) is not int or not 1 <= expected <= 16384:
        raise ProtocolError('E_FRAME', 'Invalid decoded crop bound')
    if type(info.get('decoded_size')) is not int or info['decoded_size'] != expected:
        raise ProtocolError('E_FRAME', 'Decoded size does not match requested crop')
    encoding = info.get('encoding')
    if encoding == 'raw8':
        if len(payload) != expected:
            raise ProtocolError('E_FRAME', 'Invalid raw crop length')
        output = bytes(payload)
    elif encoding == 'rle8-v1':
        if not payload or len(payload) % 2 or len(payload) >= expected:
            raise ProtocolError('E_FRAME', 'Invalid compact representation')
        output = bytearray()
        for i in range(0, len(payload), 2):
            run, value = payload[i:i+2]
            if not run or value >= 128 or len(output) + run > expected:
                raise ProtocolError('E_FRAME', 'Invalid RLE run')
            output.extend(bytes([value]) * run)
        if len(output) != expected:
            raise ProtocolError('E_FRAME', 'Incomplete RLE crop')
        output = bytes(output)
    else:
        raise ProtocolError('E_FRAME', 'Unnegotiated crop encoding')
    if any(v >= 128 for v in output) or zlib.crc32(output) != info.get('decoded_crc'):
        raise ProtocolError('E_CRC', 'Decoded indexed crop checksum mismatch')
    return output
