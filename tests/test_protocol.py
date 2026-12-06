"""Host error-path tests. These do not claim physical hardware coverage."""
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import hardware_diagnostic as diag

class Transport:
    def __init__(self, chunks):
        self.chunks=iter(chunks)
        self.writes=[]
    def write(self,data):
        self.writes.append(data)
    def read_until(self,*args):
        return next(self.chunks,b'')
    def close(self):
        pass

def test_noise_partial_frame_and_foreign_id():
    transport=Transport([b'boot log\n',b'{"id":99,"event":"done"}\n',b'{"id":1,"event":',b'"ping","ok":true}\n',b'{"id":1,"event":"done"}\n'])
    c=diag.DiagnosticClient('unused',io.StringIO(),transport)
    assert diag.event(c.request('PING'),'ping')['ok'] is True
    assert transport.writes==[b'1 PING\n']

def test_silent_device_times_out():
    c=diag.DiagnosticClient('unused',io.StringIO(),Transport([]))
    with pytest.raises(TimeoutError,match='No completion'):
        c.request('PING',timeout=0.002)

def test_restart_ack_does_not_require_done():
    c=diag.DiagnosticClient('unused',io.StringIO(),Transport([b'{"id":1,"event":"restart","ok":true}\n']))
    assert diag.event(c.request('RESTART',restart=True),'restart')['ok']

@pytest.mark.parametrize('ports',[[],[SimpleNamespace(device='COM5',vid=0x1a86,pid=0x7523),SimpleNamespace(device='COM6',vid=0x1a86,pid=0x7523)]])
def test_ambiguous_detection_requires_explicit_port(monkeypatch,ports):
    monkeypatch.setattr(diag.list_ports,'comports',lambda:ports)
    with pytest.raises(RuntimeError):
        diag.detect_port()

def test_single_adapter_detection(monkeypatch):
    monkeypatch.setattr(diag.list_ports,'comports',lambda:[SimpleNamespace(device='COM7',vid=0x1a86,pid=0x7523)])
    assert diag.detect_port()=='COM7'
