import time,pytest
from desktop.remote_actions import validate,ActionError
from desktop.remote_agent import HostAgent
from desktop.remote_windows import executable

@pytest.mark.parametrize('text',['shell:whoami','launch:C:\\Windows\\System32\\cmd.exe','key:f4','key:win','shortcut:run','move:257,0','move:1,2,3','text:ff','text:0a','text:e280ae','text:00','kdown:win'])
def test_host_rejects_unsafe_or_malformed(text):
 with pytest.raises(ActionError):validate(text,63)
@pytest.mark.parametrize('payload,permission',[('move:1,-1',1),('text:4869',2),('media:mute',4),('present:next',8),('launch:1234abcd',16)])
def test_capability_separation(payload,permission):
 assert validate(payload,permission)
 with pytest.raises(ActionError):validate(payload,63^permission)
def test_unicode_and_boundaries():
 assert validate('text:c3a9f09f8cb1',2)==('text','é🌱')
 assert validate('move:-256,256',1)[1]==(-256,256)
 with pytest.raises(ActionError):validate('text:'+'61'*49,2)
@pytest.mark.parametrize('name',['cmd.exe','WindowsPowerShell/v1.0/powershell.exe','python.exe'])
def test_interpreters_not_launchable(name):
 from pathlib import Path
 p=Path('C:/Windows/System32')/name
 if p.exists():
  with pytest.raises(ActionError):executable(p)
class Adapter:
 def __init__(self):self.keys=set();self.buttons=set();self.held_since=0;self.performed=[];self.releases=0
 def release(self):self.keys.clear();self.buttons.clear();self.held_since=0;self.releases+=1
 def perform(self,kind,args):self.performed.append((kind,args))
def test_local_disable_discards_pending_and_releases():
 adapter=Adapter();a=HostAgent(adapter,monitor=False)
 try:
  a.reserve(3);a.session=123;a.permissions=3;a.expires=time.monotonic()+5;a.device_enabled=True;a.contact=time.monotonic();adapter.keys.add('ctrl');adapter.buttons.add('left');adapter.held_since=time.monotonic()
  a.disable('test');a.actions.put((a.generation-1,{'id':1,'session':123,'payload':'text:48'}));time.sleep(.08)
  assert not adapter.performed and not adapter.keys and not adapter.buttons and not a.enabled
 finally:a.shutdown()
def test_lease_expiry_never_resumes():
 adapter=Adapter();a=HostAgent(adapter,monitor=False)
 try:
  a.reserve(1);a.device_enabled=True;a.contact=time.monotonic()-2;time.sleep(.08);assert not a.enabled
  a.contact=time.monotonic();time.sleep(.05);assert not a.enabled
 finally:a.shutdown()
def test_held_modifier_duration_revokes():
 adapter=Adapter();a=HostAgent(adapter,monitor=False)
 try:
  a.reserve(3);a.device_enabled=True;a.contact=time.monotonic();adapter.keys.add('shift');adapter.held_since=time.monotonic()-1;time.sleep(.08);assert not a.enabled and not adapter.keys
 finally:a.shutdown()


def test_emergency_stop_interrupts_in_flight_action():
 import threading
 entered=threading.Event()
 class Slow(Adapter):
  def perform(self,kind,args):
   entered.set()
   while not self.cancelled():time.sleep(.002)
   raise ActionError('E_CANCELLED')
 adapter=Slow();a=HostAgent(adapter,monitor=False)
 try:
  a.reserve(2);a.session=9;a.permissions=2;a.expires=time.monotonic()+5;a.device_enabled=True;a.contact=time.monotonic();a.actions.put((a.generation,{'id':1,'session':9,'payload':'text:4869'}));assert entered.wait(1)
  began=time.monotonic();a.disable('emergency');assert time.monotonic()-began<.15 and not a.enabled
 finally:a.shutdown()
