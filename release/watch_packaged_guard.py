"""Observe only the explicitly tested Shift key and fixed packaged guardian PID."""
from pathlib import Path
import subprocess,time,json,ctypes,psutil,os
R=Path(__file__).parent;D=Path(os.environ['LOCALAPPDATA'])/'ESP OS';out=D/'validation-guard10a.json';result=D/'validation-guard10a-observed.json'
assert not out.exists() and not result.exists()
u=ctypes.WinDLL('user32');p=subprocess.Popen([str(R/'Prueba ñ ESP OS/ESP OS.exe'),'--guard-crash-check',str(out)])
start=time.monotonic();held=False
while p.poll() is None and time.monotonic()-start<180:
 held=held or bool(u.GetAsyncKeyState(16)&0x8000);time.sleep(.005)
end=time.monotonic();record={'parent_exit_code':p.poll(),'observer_Shift_held':held}
if p.poll()==73 and out.exists():
 evidence=json.loads(out.read_text());guard=evidence['guard_pid'];deadline=time.monotonic()+2
 while time.monotonic()<deadline:
  if not (u.GetAsyncKeyState(16)&0x8000) and not psutil.pid_exists(guard):break
  time.sleep(.005)
 record.update(Shift_released=not bool(u.GetAsyncKeyState(16)&0x8000),guardian_exited=not psutil.pid_exists(guard),combined_release_exit_observed_ms=(time.monotonic()-end)*1000,parent_record=evidence)
record['status']='passed' if record.get('parent_exit_code')==73 and record.get('observer_Shift_held') and record.get('Shift_released') and record.get('guardian_exited') else 'failed'
result.write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))
