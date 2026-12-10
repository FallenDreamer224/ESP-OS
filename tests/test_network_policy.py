"""Network mutations must be blocked before any process or profile write."""
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import wlan_phase04
from network_policy import NetworkPolicyBlocked

def test_device_network_never_changes_laptop_connection(monkeypatch):
    called=[]
    monkeypatch.setattr(wlan_phase04.subprocess,'run',lambda *a,**k:called.append(a))
    with pytest.raises(NetworkPolicyBlocked):
        with wlan_phase04.device_network({'ssid':'fixture','password':'not-a-real-password'},{}):
            pytest.fail('Forbidden network context opened')
    assert called==[]

@pytest.mark.parametrize('operation',['connect','disconnect','add','delete','set'])
def test_mutating_wlan_command_never_starts(monkeypatch,operation):
    called=[]
    monkeypatch.setattr(wlan_phase04.subprocess,'run',lambda *a,**k:called.append(a))
    with pytest.raises(NetworkPolicyBlocked):wlan_phase04.wlan([operation])
    assert called==[]
