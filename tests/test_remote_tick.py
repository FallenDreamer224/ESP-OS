import io,json,time
import pytest
from desktop.remote_wire import decode_tick
from desktop.protocol import Client,ProtocolError,SerialTransport
from desktop.remote_agent import HostAgent

def frame(**updates):
    return {'f':3,'p':0,'s':7,'c':1,'r':'approved','t':5000,'q':1,'x':2,'v':[3,7,'move:1,1',0],**updates}

def test_compact_tick_is_strict_and_preserves_action_identity():
    data=decode_tick(frame())
    assert data['action']=={'id':3,'session':7,'payload':'move:1,1','age_ms':0}
    assert data['last_ack']==2 and data['grant_remaining_ms']==5000

@pytest.mark.parametrize('updates',[{'f':True},{'f':2},{'q':9},{'t':900001},{'r':'<script>'},{'v':[3,8,'move:1,1',0]},{'v':[0,7,'move:1,1',0]},{'v':[3,7,'move:1,1',-1]}])
def test_compact_tick_rejects_malformed_state(updates):
    with pytest.raises(ProtocolError):decode_tick(frame(**updates))

def test_compact_tick_evidence_redacts_action_text_and_owner_key():
    class Transport:
        def write(self,_):pass
        def read(self):return (json.dumps({'v':1,'id':1,'ok':True,'code':'OK','data':frame(v=[3,7,'text:PRIVATE',0])})+'\n').encode()
    evidence=io.StringIO();Client(Transport(),evidence).request('RP_TICK PRIVATE_KEY 2,OK')
    assert 'PRIVATE_KEY' not in evidence.getvalue() and 'text:PRIVATE' not in evidence.getvalue()

def test_completed_action_is_acknowledged_in_same_tick_that_receives_next():
    class Adapter:
        def __init__(self):self.keys=set();self.buttons=set();self.held_since=0;self.performed=[]
        def release(self):self.keys.clear();self.buttons.clear()
        def perform(self,kind,args):self.performed.append((kind,args))
    class Device:
        transport=object.__new__(SerialTransport)
        def __init__(self):self.commands=[]
        def request(self,command,timeout=None):self.commands.append(command);return {'code':'OK','data':frame()}
    adapter=Adapter();agent=HostAgent(adapter,monitor=False);client=Device()
    try:
        agent.reserve(1);agent.key='1'*32;agent.session=7;agent.permissions=1;agent.expires=time.monotonic()+5;agent.device_enabled=True;agent.contact=time.monotonic();agent.fast=True;agent.next_full=agent.next_telem=time.monotonic()+100;agent.done.put({'id':2,'code':'OK'})
        agent.service(client);deadline=time.monotonic()+1
        while not adapter.performed and time.monotonic()<deadline:time.sleep(.005)
        assert client.commands==['RP_TICK '+'1'*32+' 2,OK']
        assert adapter.performed==[('move',(1,1))]
    finally:agent.shutdown()
