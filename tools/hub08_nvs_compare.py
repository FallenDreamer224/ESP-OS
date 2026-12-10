"""Offline acceptance comparison; permit only original Core boot bookkeeping."""
import zlib
from pathlib import Path

def entries(path):
 raw=Path(path).read_bytes()
 if len(raw)!=20480:raise ValueError('NVS size mismatch')
 pages=[raw[i:i+4096] for i in range(0,len(raw),4096) if raw[i:i+4]!=b'\xff'*4]
 pages.sort(key=lambda p:int.from_bytes(p[4:8],'little'));result={}
 for page in pages:
  bitmap=int.from_bytes(page[32:64],'little');i=0
  while i<126:
   if (bitmap>>(2*i))&3!=2:i+=1;continue
   e=page[64+32*i:96+32*i];ns,kind,span,chunk=e[:4]
   if not 1<=span<=126-i or any((bitmap>>(2*j))&3!=2 for j in range(i,i+span)):raise ValueError('Invalid NVS entry span')
   if zlib.crc32(e[:4]+e[8:],0xffffffff)!=int.from_bytes(e[4:8],'little'):raise ValueError('Invalid NVS entry CRC')
   key=e[8:24].split(b'\0')[0].decode('ascii')
   result[(ns,key,kind,chunk)]=e[24:32]+page[96+32*i:64+32*(i+span)];i+=span
 return result

def compare(before,after):
 a=entries(before);b=entries(after);key=(0,'esp-os-core',1,255)
 if key not in a or key not in b or a[key]!=b[key]:raise ValueError('Core namespace identity changed')
 ns=a[key][0];allowed={(ns,'boots',4,255),(ns,'booting',1,255)}
 changed=[k for k in set(a)|set(b) if a.get(k)!=b.get(k)]
 return {'before_entries':len(a),'after_entries':len(b),'changed_entries':len(changed),'user_entries_equal':all(k in allowed and k in a and k in b for k in changed),'boot_metadata_changed':[k[1] for k in changed if k in allowed]}
