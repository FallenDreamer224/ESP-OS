"""Regression tests for the reproduced executor/UI/lease coupling and error loss."""
import threading,time
import pytest
from desktop.remote_agent import HostAgent
from desktop.remote_actions import ActionError
from desktop.protocol import SerialTransport

class Slow:
 def __init__(self):self.keys=set();self.buttons=set();self.held_since=0;self.entered=threading.Event();self.unblock=threading.Event();self.performed=0
 def release(self):self.keys.clear();self.buttons.clear();self.held_since=0
 def perform(self,*args):self.entered.set();self.unblock.wait(3);self.performed+=1

def active(adapter):
 a=HostAgent(adapter,monitor=False);a.reserve(2);a.session=9;a.permissions=2;a.expires=time.monotonic()+10;a.device_enabled=True;a.contact=time.monotonic();return a
def put(a,id=1):a.actions.put((a.generation,{'id':id,'session':9,'payload':'text:41','age_ms':0,'host_received_at':time.monotonic()}))

def test_view_and_local_stop_do_not_wait_for_blocked_executor():
 adapter=Slow();a=active(adapter)
 try:
  put(a);assert adapter.entered.wait(1);started=time.monotonic();a.view();assert time.monotonic()-started<.1
  started=time.monotonic();a.disable('test local STOP');assert time.monotonic()-started<.1
  assert not a.enabled and a.stop_input.is_set() and not a.release_ready.is_set()
  with pytest.raises(ActionError):a.reserve(2)
  adapter.unblock.set();assert a.release_ready.wait(1);assert not a.enabled and a.done.empty()
 finally:adapter.unblock.set();a.shutdown()

def test_contact_watchdog_revokes_while_executor_is_blocked():
 adapter=Slow();a=active(adapter)
 try:
  put(a);assert adapter.entered.wait(1);a.contact=time.monotonic()-1.3
  limit=time.monotonic()+.15
  while a.enabled and time.monotonic()<limit:time.sleep(.005)
  assert not a.enabled and a.reason=='local_USB_lease_expired' and not adapter.unblock.is_set()
 finally:adapter.unblock.set();a.shutdown()

def test_fresh_contact_prevents_stale_watchdog_decision():
 adapter=Slow();a=active(adapter)
 try:
  generation=a.generation;old=a.contact;a.contact=time.monotonic()+.001
  assert a.disable('stale lease',expected_generation=generation,expected_contact=old) is False
  assert a.enabled and not a.stop_input.is_set()
 finally:adapter.unblock.set();a.shutdown()

def test_previous_generation_cannot_revoke_fresh_local_enable():
 adapter=Slow();a=active(adapter)
 try:
  old=a.generation;a.disable();a.device_enabled=False;a.reserve(2);assert a.disable('stale observer',expected_generation=old) is False;assert a.enabled
 finally:adapter.unblock.set();a.shutdown()

def test_terminal_target_rejection_is_acknowledged_before_generic_revocation():
 class Reject(Slow):
  def perform(self,*args):raise ActionError('E_TARGET')
 class Device:
  transport=object.__new__(SerialTransport)
  def __init__(self):self.commands=[]
  def request(self,command,timeout=None):self.commands.append(command);return {'code':'OK','data':{}}
 adapter=Reject();a=active(adapter);c=Device()
 try:
  key=a.key;put(a);limit=time.monotonic()+1
  while a.enabled and time.monotonic()<limit:time.sleep(.005)
  a.service(c);assert c.commands==[f'RP_ACK {key} 1,E_TARGET'];assert a.key is None and not a.device_enabled
 finally:a.shutdown()

def test_bounded_trace_drops_payloads_and_retains_numeric_timing():
 from desktop.remote_diagnostics import RemoteTrace
 trace=RemoteTrace()
 for i in range(200):trace.add('usb',id=i,verb='RP_TICK',payload='PRIVATE',token='SECRET')
 view=trace.snapshot();assert len(view['events'])==128 and view['overwritten']==72
 assert all('payload' not in row and 'token' not in row for row in view['events'])


def test_a_new_key_cannot_replace_an_unrevoked_device_owner():
 adapter=Slow();a=active(adapter)
 try:
  original=a.key
  with pytest.raises(ActionError) as ex:a.reserve(2)
  assert ex.value.code=='E_BUSY' and a.key==original
 finally:adapter.unblock.set();a.shutdown()


def test_history_records_safe_mouse_buttons_without_retaining_typed_text():
 class Fast(Slow):
  def perform(self,*args):pass
 adapter=Fast();a=active(adapter);a.permissions=3
 try:
  for id_,payload in [(1,'click:left'),(2,'click:right'),(3,'text:50524956415445')]:
   a.actions.put((a.generation,{'id':id_,'session':9,'payload':payload,'age_ms':0,'host_received_at':time.monotonic()}))
  deadline=time.monotonic()+1
  while len(a.history)<3 and time.monotonic()<deadline:time.sleep(.005)
  rows=list(a.history);assert [r['button'] for r in rows]==['left','right',None]
  assert 'PRIVATE' not in str(rows) and '50524956415445' not in str(rows)
 finally:a.shutdown()
