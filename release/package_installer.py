"""Create a per-user installer from the curated frozen tree. No serial access."""
from pathlib import Path
import sys,subprocess,hashlib,json,zipfile
R=Path(__file__).resolve().parents[1];B=R/'builds/release10';D=B/'dist/ESP OS';O=R/'releases/1.0.0-rc.1';O.mkdir(parents=True,exist_ok=True)
files=sorted(p.relative_to(D) for p in D.rglob('*') if p.is_file())
assert files and all('..' not in p.parts for p in files)
base=(R/'release/installer.nsi').read_text(encoding='utf-8')
owned='\n'.join('  Delete "$INSTDIR\\'+str(p)+'"' for p in files)
dirs=sorted({p.parent for p in files if len(p.parts)>1},key=lambda p:len(p.parts),reverse=True)
# Include all ancestors, then remove only directories that are actually empty.
dirs=sorted({q for p in dirs for q in [p,*p.parents] if str(q)!='.'},key=lambda p:(len(p.parts),str(p)),reverse=True)
owned+='\n'+'\n'.join('  RMDir "$INSTDIR\\'+str(p)+'"' for p in dirs)
script=base.replace('@PAYLOAD@',str(D)).replace('@OUTPUT@',str(O/'ESP-OS-1.0.0-rc.1-Setup.exe')).replace('@ICON@',str(R/'assets/esp_os.ico')).replace('@OWNED_DELETE@',owned)
nsi=B/'installer.nsi';nsi.write_text(script,encoding='utf-8-sig')
subprocess.run([sys.argv[1],'/V2',str(nsi)],check=True)
zip_path=O/'ESP-OS-1.0.0-rc.1-Portable.zip'
with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in files:z.write(D/p,'ESP OS/'+p.as_posix())
print(O)
