"""Independent host-side Remote PC grammar. Never executes payloads as code."""
import re,unicodedata
MOUSE,KEYBOARD,MEDIA,PRESENTATION,LAUNCHER,MONITOR=1,2,4,8,16,32
KEYS={'left','right','up','down','home','end','pageup','pagedown','backspace','delete','enter','escape','space','tab'}
BUTTONS={'left','right','middle'};MODIFIERS={'shift','ctrl','alt'}
class ActionError(Exception):
 def __init__(self,code):self.code=code;super().__init__(code)
def validate(payload,permissions):
 if not isinstance(payload,str) or len(payload)>103 or not payload.isascii() or ':' not in payload:raise ActionError('E_INPUT')
 kind,value=payload.split(':',1);args=value;cap=0
 if kind=='move':
  if not re.fullmatch(r'-?\d{1,3},-?\d{1,3}',value):raise ActionError('E_INPUT')
  args=tuple(map(int,value.split(',')))
  if any(abs(x)>256 for x in args):raise ActionError('E_INPUT')
  cap=MOUSE
 elif kind in ['scroll','hscroll']:
  if not re.fullmatch(r'-?\d',value) or abs(int(value))>5:raise ActionError('E_INPUT')
  args=int(value);cap=MOUSE
 elif kind in ['click','mdown','mup','double']:
  if value not in BUTTONS or kind=='double' and value!='left':raise ActionError('E_INPUT')
  cap=MOUSE
 elif kind=='text':
  if not re.fullmatch(r'(?:[0-9a-f]{2}){1,48}',value):raise ActionError('E_INPUT')
  try:args=bytes.fromhex(value).decode('utf-8','strict')
  except UnicodeError:raise ActionError('E_INPUT') from None
  if any(unicodedata.category(c) in ['Cc','Cf','Cs'] for c in args):raise ActionError('E_INPUT')
  cap=KEYBOARD
 elif kind=='key':
  if value not in KEYS:raise ActionError('E_INPUT')
  cap=KEYBOARD
 elif kind in ['kdown','kup']:
  if value not in MODIFIERS:raise ActionError('E_INPUT')
  cap=KEYBOARD
 elif kind=='shortcut':
  if value not in ['selectall','undo','redo']:raise ActionError('E_INPUT')
  cap=KEYBOARD
 elif kind=='media':
  if value not in ['playpause','next','previous','stop','volup','voldown','mute','unmute']:raise ActionError('E_INPUT')
  cap=MEDIA
 elif kind=='present':
  if value not in ['next','previous','start','end']:raise ActionError('E_INPUT')
  cap=PRESENTATION
 elif kind=='launch':
  if not re.fullmatch('[0-9a-f]{8}',value):raise ActionError('E_INPUT')
  cap=LAUNCHER
 else:raise ActionError('E_INPUT')
 if not permissions&cap:raise ActionError('E_PERMISSION')
 return kind,args
