"""Visible, window-scoped Windows input and fixed media APIs. No shell or capture."""
import ctypes as C,ctypes.wintypes as W,os,subprocess,time,uuid
from pathlib import Path
import pyautogui as gui
import psutil
from .remote_actions import ActionError
from .remote_guard_link import ReleaseGuard
gui.FAILSAFE=True
gui.PAUSE=.01
user=C.WinDLL('user32',use_last_error=True);ole=C.OleDLL('ole32');kernel=C.WinDLL('kernel32',use_last_error=True)
user.GetForegroundWindow.restype=W.HWND
user.SetCursorPos.argtypes=[C.c_int,C.c_int];user.SetCursorPos.restype=W.BOOL
user.IsWindow.argtypes=[W.HWND];user.IsWindowVisible.argtypes=[W.HWND]
user.GetWindowThreadProcessId.argtypes=[W.HWND,C.POINTER(W.DWORD)]
user.GetWindowRect.argtypes=[W.HWND,C.POINTER(W.RECT)]
user.GetClassNameW.argtypes=[W.HWND,W.LPWSTR,C.c_int]
user.GetWindowTextLengthW.argtypes=[W.HWND];user.GetWindowTextW.argtypes=[W.HWND,W.LPWSTR,C.c_int]
user.GetAncestor.argtypes=[W.HWND,W.UINT];user.GetAncestor.restype=W.HWND
user.WindowFromPoint.argtypes=[W.POINT];user.WindowFromPoint.restype=W.HWND
DENIED={'cmd','powershell','pwsh','python','pythonw','wscript','cscript','mshta','rundll32','regsvr32','conhost','wt','windowsterminal','regedit','taskmgr','mmc','consent','credentialuibroker','logonui','lockapp','sechealthui','smartscreen','explorer','control','msiexec','bash','wsl','node','java','javaw','cdb','windbg','debug','reg','schtasks','wmic','msbuild','installutil','certutil','curl','bitsadmin','mstsc','quickassist','teamviewer','anydesk'}
def process_path(hwnd):
 pid=W.DWORD();user.GetWindowThreadProcessId(hwnd,C.byref(pid));return pid.value,Path(psutil.Process(pid.value).exe()).resolve()
def windows():
 rows=[]
 @C.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
 def visit(hwnd,_):
  if not user.IsWindowVisible(hwnd) or user.GetWindowTextLengthW(hwnd)<=0:return True
  try:
   pid,path=process_path(hwnd)
   if path.stem.lower() in DENIED:return True
   title=C.create_unicode_buffer(256);user.GetWindowTextW(hwnd,title,256);rows.append({'hwnd':int(hwnd),'pid':pid,'path':str(path),'title':title.value})
  except (OSError,psutil.Error):pass
  return True
 user.EnumWindows(visit,0);return rows
def executable(path):
 p=Path(path).resolve(strict=True)
 if not p.is_file() or p.suffix.lower()!='.exe' or str(p).startswith('\\') or p.stem.lower() in DENIED or any(x in p.stem.lower() for x in ['powershell','terminal','credential','security','defender']):raise ActionError('E_PERMISSION')
 # Inspect PE OriginalFilename as well, so ordinary renamed interpreters are refused.
 version=C.WinDLL('version');size=version.GetFileVersionInfoSizeW(str(p),None)
 if size:
  data=C.create_string_buffer(size)
  if version.GetFileVersionInfoW(str(p),0,size,data):
   ptr=C.c_void_p();length=W.UINT()
   if version.VerQueryValueW(data,'\\VarFileInfo\\Translation',C.byref(ptr),C.byref(length)) and length.value>=4:
    pair=C.cast(ptr,C.POINTER(C.c_ushort));key=f'\\StringFileInfo\\{pair[0]:04x}{pair[1]:04x}\\OriginalFilename'
    if version.VerQueryValueW(data,key,C.byref(ptr),C.byref(length)):
     original=C.wstring_at(ptr).lower()
     if Path(original).stem in DENIED:raise ActionError('E_PERMISSION')
 stat=p.stat();return {'path':str(p),'size':stat.st_size,'mtime_ns':stat.st_mtime_ns}
class GUID(C.Structure):
 _fields_=[('data',C.c_ubyte*16)]
 def __init__(self,value):super().__init__((C.c_ubyte*16).from_buffer_copy(uuid.UUID(value).bytes_le))
def comcall(pointer,index,result,args,*values):
 address=C.cast(pointer,C.POINTER(C.POINTER(C.c_void_p))).contents[index]
 return C.WINFUNCTYPE(result,C.c_void_p,*args)(address)(pointer,*values)
def audio(operation=None):
 initialized=ole.CoInitializeEx(None,0)>=0;enumerator=C.c_void_p();device=C.c_void_p();volume=C.c_void_p()
 try:
  cls=GUID('bcde0395-e52f-467c-8e3d-c4579291692e');iid=GUID('a95664d2-9614-4f35-a746-de8db63617e6');endpoint=GUID('5cdf2c82-841e-4546-9722-0cf74078229a')
  if ole.CoCreateInstance(C.byref(cls),None,23,C.byref(iid),C.byref(enumerator))<0:raise OSError('Audio unavailable')
  if comcall(enumerator,4,C.c_long,[C.c_int,C.c_int,C.POINTER(C.c_void_p)],0,1,C.byref(device))<0:raise OSError('Audio endpoint unavailable')
  if comcall(device,3,C.c_long,[C.POINTER(GUID),W.DWORD,C.c_void_p,C.POINTER(C.c_void_p)],C.byref(endpoint),23,None,C.byref(volume))<0:raise OSError('Volume unavailable')
  scalar=C.c_float();mute=W.BOOL()
  if comcall(volume,9,C.c_long,[C.POINTER(C.c_float)],C.byref(scalar))<0 or comcall(volume,15,C.c_long,[C.POINTER(W.BOOL)],C.byref(mute))<0:raise OSError('Volume read failed')
  before={'level':scalar.value,'muted':bool(mute.value)}
  if operation in ['volup','voldown']:
   value=min(1.,max(0.,scalar.value+(.02 if operation=='volup' else -.02)))
   if comcall(volume,7,C.c_long,[C.c_float,C.c_void_p],value,None)<0:raise OSError('Volume change failed')
  elif operation in ['mute','unmute']:
   if comcall(volume,14,C.c_long,[W.BOOL,C.c_void_p],operation=='mute',None)<0:raise OSError('Mute change failed')
  elif isinstance(operation,dict):
   comcall(volume,7,C.c_long,[C.c_float,C.c_void_p],operation['level'],None);comcall(volume,14,C.c_long,[W.BOOL,C.c_void_p],operation['muted'],None)
  return before
 finally:
  for p in [volume,device,enumerator]:
   if p:comcall(p,2,W.ULONG,[])
  if initialized:ole.CoUninitialize()
# SendInput Unicode packets preserve UTF-16; ordinary keys follow the current Windows layout.
ULONG_PTR=C.c_size_t
class KEYBDINPUT(C.Structure):_fields_=[('vk',W.WORD),('scan',W.WORD),('flags',W.DWORD),('time',W.DWORD),('extra',ULONG_PTR)]
class MOUSEINPUT(C.Structure):_fields_=[('dx',W.LONG),('dy',W.LONG),('data',W.DWORD),('flags',W.DWORD),('time',W.DWORD),('extra',ULONG_PTR)]
class UNION(C.Union):_fields_=[('ki',KEYBDINPUT),('mi',MOUSEINPUT)]
class INPUT(C.Structure):_anonymous_=['u'];_fields_=[('type',W.DWORD),('u',UNION)]
user.SendInput.argtypes=[W.UINT,C.POINTER(INPUT),C.c_int];user.SendInput.restype=W.UINT
def packets(items):
 array=(INPUT*len(items))(*items)
 if user.SendInput(len(array),array,C.sizeof(INPUT))!=len(items):raise ActionError('E_EXEC')
class WindowsInput:
 def __init__(self):self.targets={};self.buttons=set();self.keys=set();self.held_since=0;self.apps={};self.cancelled=lambda:False;self.guard=ReleaseGuard();self.sensitivity=1.;self.target_failure=0
 def approve(self,hwnd,profile='input',sandbox=False):
  if not user.IsWindow(hwnd):raise ActionError('E_TARGET')
  pid,path=process_path(hwnd);cls=C.create_unicode_buffer(128);user.GetClassNameW(hwnd,cls,128)
  if path.stem.lower() in DENIED and not (sandbox and pid==os.getpid()):raise ActionError('E_PERMISSION')
  if profile=='presentation' and path.name.lower() not in ['powerpnt.exe','soffice.bin']:raise ActionError('E_PERMISSION')
  if cls.value in ['#32770','Shell_TrayWnd','Progman','WorkerW']:raise ActionError('E_TARGET')
  self.targets[int(hwnd)]={'pid':pid,'path':str(path),'profile':profile,'sandbox':sandbox}
 def reject_target(self,reason):self.target_failure=reason;raise ActionError('E_TARGET')
 def target(self,presentation=False):
  hwnd=int(user.GetForegroundWindow() or 0);approved=self.targets.get(hwnd)
  if not approved:self.reject_target(1)
  if not user.IsWindowVisible(hwnd):self.reject_target(2)
  pid,path=process_path(hwnd)
  if pid!=approved['pid']:self.reject_target(3)
  if str(path)!=approved['path']:self.reject_target(4)
  if presentation and approved['profile'] not in ['presentation','sandbox']:self.reject_target(5)
  cls=C.create_unicode_buffer(128);user.GetClassNameW(hwnd,cls,128)
  if cls.value=='#32770':self.reject_target(6)
  return hwnd
 def mask(self):return sum({'shift':1,'ctrl':2,'alt':4}[k] for k in self.keys)+sum({'left':8,'right':16,'middle':32}[k] for k in self.buttons)
 def release(self):
  # Key/button UP only, even at a PyAutoGUI fail-safe corner. Never suppress fail-safe for actions.
  events=[]
  for key in self.keys:events.append(INPUT(type=1,ki=KEYBDINPUT(vk={'ctrl':17,'shift':16,'alt':18}[key],flags=2)))
  for button in self.buttons:events.append(INPUT(type=0,mi=MOUSEINPUT(flags={'left':4,'right':16,'middle':64}[button])))
  self.keys.clear();self.buttons.clear();self.held_since=0
  if events:packets(events)
  self.guard.stop()
 def perform(self,kind,value):
  self.target_failure=0
  if self.cancelled():raise ActionError('E_CANCELLED')
  gui.failSafeCheck()
  if kind=='launch':
   row=self.apps.get(value)
   if not row:raise ActionError('E_PERMISSION')
   if executable(row['path'])!={k:row[k] for k in ['path','size','mtime_ns']}:raise ActionError('E_PERMISSION')
   subprocess.Popen([row['path']],cwd=str(Path(row['path']).parent),shell=False);return
  if kind=='media':
   if value in ['volup','voldown','mute','unmute']:audio(value)
   else:
    vk={'playpause':179,'next':176,'previous':177,'stop':178}[value];packets([INPUT(type=1,ki=KEYBDINPUT(vk=vk)),INPUT(type=1,ki=KEYBDINPUT(vk=vk,flags=2))])
   return
  hwnd=self.target(kind=='present')
  if self.keys and kind not in ['kup','kdown']:raise ActionError('E_PERMISSION')
  if self.buttons and kind not in ['move','mup']:raise ActionError('E_PERMISSION')
  if kind=='move':
   rect=W.RECT();user.GetWindowRect(hwnd,C.byref(rect));x,y=gui.position();x=max(rect.left+12,min(rect.right-12,x+round(value[0]*self.sensitivity)));y=max(rect.top+35,min(rect.bottom-12,y+round(value[1]*self.sensitivity)));
   if not user.SetCursorPos(x,y):raise ActionError('E_EXEC')
   gui.failSafeCheck()
  elif kind in ['click','double','mdown','mup','scroll','hscroll']:
   rect=W.RECT();user.GetWindowRect(hwnd,C.byref(rect));x,y=gui.position()
   if not rect.left+8<x<rect.right-8 or not rect.top+32<y<rect.bottom-8:self.reject_target(7)
   if int(user.GetAncestor(user.WindowFromPoint(W.POINT(x,y)),2) or 0)!=hwnd:self.reject_target(8)
   if kind in ['click','double']:gui.click(button=value,clicks=2 if kind=='double' else 1,interval=.03)
   elif kind=='mdown':
    if value in self.buttons:raise ActionError('E_INPUT')
    
    if user.GetAsyncKeyState({'left':1,'right':2,'middle':4}[value])&0x8000:raise ActionError('E_PERMISSION')
    self.guard.arm(self.mask()|{'left':8,'right':16,'middle':32}[value]);
    if self.cancelled():raise ActionError('E_CANCELLED')
    self.target();gui.mouseDown(button=value);self.buttons.add(value);self.held_since=self.held_since or time.monotonic()
   elif kind=='mup':
    if value not in self.buttons:raise ActionError('E_INPUT')
    gui.mouseUp(button=value);self.buttons.remove(value);self.guard.arm(self.mask())
    if not self.buttons and not self.keys:self.held_since=0
   elif kind=='scroll':gui.scroll(value)
   else:packets([INPUT(type=0,mi=MOUSEINPUT(data=value*120&0xffffffff,flags=0x1000))])
  elif kind=='text':
   # Let Windows/Qt commit each Unicode code point before the next packet.
   # A single burst can reorder a supplementary character ahead of preceding BMP text.
   for character in value:
    if self.cancelled():raise ActionError('E_CANCELLED')
    self.target();words=character.encode('utf-16-le');events=[]
    for i in range(0,len(words),2):
     code=int.from_bytes(words[i:i+2],'little');events.extend([INPUT(type=1,ki=KEYBDINPUT(scan=code,flags=4)),INPUT(type=1,ki=KEYBDINPUT(scan=code,flags=6))])
    packets(events);time.sleep(.01)
  elif kind=='key':
   vk={'left':37,'right':39,'up':38,'down':40,'home':36,'end':35,'pageup':33,'pagedown':34,'backspace':8,'delete':46,'enter':13,'escape':27,'space':32,'tab':9}[value];packets([INPUT(type=1,ki=KEYBDINPUT(vk=vk)),INPUT(type=1,ki=KEYBDINPUT(vk=vk,flags=2))])
  elif kind=='kdown':
   if value in self.keys:raise ActionError('E_INPUT')
   
   if user.GetAsyncKeyState({'ctrl':17,'shift':16,'alt':18}[value])&0x8000:raise ActionError('E_PERMISSION')
   self.guard.arm(self.mask()|{'shift':1,'ctrl':2,'alt':4}[value]);
   if self.cancelled():raise ActionError('E_CANCELLED')
   self.target();gui.keyDown(value);self.keys.add(value);self.held_since=self.held_since or time.monotonic()
  elif kind=='kup':
   if value not in self.keys:raise ActionError('E_INPUT')
   gui.keyUp(value);self.keys.remove(value);self.guard.arm(self.mask())
   if not self.buttons and not self.keys:self.held_since=0
  elif kind=='shortcut':
   vk=ord({'selectall':'A','undo':'Z','redo':'Y'}[value]);packets([INPUT(type=1,ki=KEYBDINPUT(vk=17)),INPUT(type=1,ki=KEYBDINPUT(vk=vk)),INPUT(type=1,ki=KEYBDINPUT(vk=vk,flags=2)),INPUT(type=1,ki=KEYBDINPUT(vk=17,flags=2))])
  elif kind=='present':
   vk={'next':39,'previous':37,'start':116,'end':27}[value];packets([INPUT(type=1,ki=KEYBDINPUT(vk=vk)),INPUT(type=1,ki=KEYBDINPUT(vk=vk,flags=2))])
