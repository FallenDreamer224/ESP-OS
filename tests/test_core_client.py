import json
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from desktop.protocol import Client,ProtocolError

class Transport:
    def __init__(self,chunks):self.chunks=iter(chunks);self.sent=[]
    def write(self,data):self.sent.append(data)
    def read(self):return next(self.chunks,b'')
    def close(self):pass

def frame(id=1,**kwargs):return json.dumps(dict(v=1,id=id,ok=True,code='OK',data={},**kwargs)).encode()+b'\n'
def test_fragmented_tcp_response_and_wrong_id():
    data=frame();c=Client(Transport([b'boot log\n'+frame(id=10)+data[:12],data[12:]]))
    assert c.request('PING')['ok']
def test_timeout_is_finite():
    with pytest.raises(ProtocolError,match='E_TIMEOUT'):Client(Transport([])).request('PING',timeout=.003)
def test_restart_detected():
    with pytest.raises(ProtocolError,match='E_RESTART'):Client(Transport([b'{"event":"boot"}\n'])).request('PING')
@pytest.mark.parametrize('command',['X'*193,'PING\nRESTART'])
def test_reject_unsafe_host_frames(command):
    t=Transport([])
    with pytest.raises(ProtocolError):Client(t).request(command)
    assert not t.sent
def test_oversized_device_response():
    with pytest.raises(ProtocolError,match='E_FRAME'):Client(Transport([b'X'*4097+b'\n'])).request('PING')

@pytest.mark.parametrize('tcp,deadline,success',[(True,None,True),(True,2,False),(False,None,False)])
def test_delayed_response_transport_deadline_without_resending(monkeypatch,tcp,deadline,success):
    import desktop.protocol as protocol
    clock=[0.]
    monkeypatch.setattr(protocol.time,'monotonic',lambda:clock[0])
    class Delayed(protocol.TcpTransport if tcp else Transport):
        def __init__(self):self.sent=[]
        def write(self,data):self.sent.append(data)
        def read(self):
            clock[0]+=1
            return frame() if clock[0]==4 else b''
    transport=Delayed();client=Client(transport)
    if success:assert client.request('PING',timeout=deadline)['ok']
    else:
        with pytest.raises(ProtocolError,match='E_TIMEOUT'):client.request('PING',timeout=deadline)
    assert len(transport.sent)==1
