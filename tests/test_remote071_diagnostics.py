import copy
import pytest
from desktop.remote_diagnostics import decode_diagnostics
from desktop.protocol import ProtocolError

def fixture():
 return dict(schema=1,clock_ms=500,session=1,count=1,overwritten=0,queue_high=1,queue_max_ms=2,ack_max_ms=3,handler_max_us=50,receive_max_ms=2,send_max_ms=1,tick_gap_max_ms=4,controller_gap_max_ms=600,browser_reported=[0]*15,samples=[[1,1,100,5,2,102,105,50,1,31]])

def test_numeric_device_trace_retains_independent_clock_boundaries():
 value=decode_diagnostics(fixture());assert value['samples'][0][2]==100 and value['samples'][0][6]==105

@pytest.mark.parametrize('change',[{'clock_ms':True},{'queue_high':9},{'browser_reported':[0]*16},{'samples':[[0]*10]},{'count':2},{'schema':2}])
def test_malformed_device_trace_is_rejected(change):
 value=fixture();value.update(change)
 with pytest.raises(ProtocolError):decode_diagnostics(value)
