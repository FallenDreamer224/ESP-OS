"""Visible per-enable release-only watchdog. Private inherited pipe; no input-down API."""
import ctypes as C,ctypes.wintypes as W,sys,threading,time
user=C.WinDLL('user32',use_last_error=True);kernel=C.WinDLL('kernel32',use_last_error=True)
PTR=C.c_size_t;RESULT=C.c_ssize_t
class KI(C.Structure):_fields_=[('vk',W.WORD),('scan',W.WORD),('flags',W.DWORD),('time',W.DWORD),('extra',PTR)]
class MI(C.Structure):_fields_=[('x',W.LONG),('y',W.LONG),('data',W.DWORD),('flags',W.DWORD),('time',W.DWORD),('extra',PTR)]
class U(C.Union):_fields_=[('ki',KI),('mi',MI)]
class INPUT(C.Structure):_anonymous_=['u'];_fields_=[('type',W.DWORD),('u',U)]
kernel.CloseHandle.argtypes=[W.HANDLE]
user.SendInput.argtypes=[W.UINT,C.POINTER(INPUT),C.c_int]
def release(mask):
 events=[]
 for bit,vk in [(1,16),(2,17),(4,18)]:
  if mask&bit:events.append(INPUT(type=1,ki=KI(vk=vk,flags=2)))
 for bit,flag in [(8,4),(16,16),(32,64)]:
  if mask&bit:events.append(INPUT(type=0,mi=MI(flags=flag)))
 if events:user.SendInput(len(events),(INPUT*len(events))(*events),C.sizeof(INPUT))
def main():
 parent_pid=int(sys.argv[1]);kernel.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];kernel.OpenProcess.restype=W.HANDLE;kernel.WaitForSingleObject.argtypes=[W.HANDLE,W.DWORD];parent=kernel.OpenProcess(0x100000,False,parent_pid)
 if not parent:return
 lock=threading.Lock();state={'mask':0,'seen':time.monotonic(),'running':True,'deadlines':{}}
 def output(text):sys.stdout.write(text+'\n');sys.stdout.flush()
 def stop():
  with lock:mask=state['mask'];state['mask']=0;state['running']=False
  release(mask)
 def read():
  try:
   while True:
    line=sys.stdin.readline(32)
    if not line or not line.endswith('\n'):break
    text=line.strip()
    if text=='P':
     with lock:state['seen']=time.monotonic()
    elif text.startswith('H ') and text[2:].isdigit() and 0<=int(text[2:])<=63:
     mask=int(text[2:]);now=time.monotonic()
     with lock:
      previous=state['mask'];state['mask']=mask
      for bit in [1,2,4,8,16,32]:
       if mask&bit and not previous&bit:state['deadlines'][bit]=now+(.75 if bit<8 else 2.)
       if not mask&bit:state['deadlines'].pop(bit,None)
     output('A '+str(mask))
    else:break
  finally:stop()
 callback=C.WINFUNCTYPE(RESULT,W.HWND,W.UINT,W.WPARAM,W.LPARAM)
 user.DefWindowProcW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM];user.DefWindowProcW.restype=RESULT;user.DestroyWindow.argtypes=[W.HWND]
 @callback
 def proc(hwnd,msg,wp,lp):
  if msg==0x10 or msg==0x111 and wp&0xffff==1:stop();user.DestroyWindow(hwnd);return 0
  return user.DefWindowProcW(hwnd,msg,wp,lp)
 class WC(C.Structure):_fields_=[('size',W.UINT),('style',W.UINT),('proc',callback),('classExtra',C.c_int),('windowExtra',C.c_int),('instance',W.HINSTANCE),('icon',W.HICON),('cursor',W.HANDLE),('background',W.HBRUSH),('menu',W.LPCWSTR),('name',W.LPCWSTR),('smallIcon',W.HICON)]
 kernel.GetModuleHandleW.restype=W.HMODULE;instance=kernel.GetModuleHandleW(None);wc=WC();wc.size=C.sizeof(WC);wc.proc=proc;wc.instance=instance;wc.background=6;wc.name='ESP_OS_ReleaseOnlyGuard';user.RegisterClassExW(C.byref(wc))
 user.CreateWindowExW.argtypes=[W.DWORD,W.LPCWSTR,W.LPCWSTR,W.DWORD,C.c_int,C.c_int,C.c_int,C.c_int,W.HWND,W.HMENU,W.HINSTANCE,C.c_void_p];user.CreateWindowExW.restype=W.HWND
 width=user.GetSystemMetrics(0);window=user.CreateWindowExW(0x08000088,wc.name,'ESP OS · Input release guard',0x10c80000,max(0,width-390),40,370,115,None,None,instance,None)
 if not window:stop();return
 label=user.CreateWindowExW(0,'STATIC','Remote PC safety guard · no held controls',0x50000000,10,8,345,20,window,None,instance,None)
 user.CreateWindowExW(0,'BUTTON','STOP / REVOKE REMOTE CONTROL',0x50010000,10,34,340,30,window,W.HMENU(1),instance,None)
 user.SetWindowTextW.argtypes=[W.HWND,W.LPCWSTR];threading.Thread(target=read,daemon=True).start();output('R');message=W.MSG()
 try:
  while True:
   with lock:running=state['running'];mask=state['mask'];seen=state['seen'];expired=any(time.monotonic()>=v for v in state['deadlines'].values())
   if not running or expired or time.monotonic()-seen>.6 or kernel.WaitForSingleObject(parent,0)!=258:break
   while user.PeekMessageW(C.byref(message),None,0,0,1):user.TranslateMessage(C.byref(message));user.DispatchMessageW(C.byref(message))
   user.SetWindowTextW(label,'Held controls have a short safety lease' if mask else 'Remote PC safety guard · no held controls');time.sleep(.025)
 finally:stop();user.DestroyWindow(window);kernel.CloseHandle(parent)
if __name__=='__main__':main()
