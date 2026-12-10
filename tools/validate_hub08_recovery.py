"""Authorized controlled app0-only interruption. Run after owner's BOOT/EN step."""
from pathlib import Path
import sys,json,time,re,subprocess,hashlib,queue,threading
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from desktop.firmware_hub import Hub,inspect_manifest
from tools.hardware_diagnostic import detect_port
from esptool.cmds import detect_chip
if len(sys.argv)!=3 or sys.argv[1]!='CONFIRM_APP0_INTERRUPTION_AFTER_OWNER_BOOT_EN':raise SystemExit('Requires owner BOOT/EN confirmation and a fresh label; writes app0 then restores a verified private snapshot')
label=sys.argv[2];assert label.isascii() and label.isalnum() and len(label)<=24
out=ROOT/'data/phase08'/(label+'-interrupted.json');assert not out.exists()
record={'role':'Physical ROM/no-reset check and controlled actual app0 write interruption; no whole-chip erase or eFuse changes','tests':[]};port=detect_port();hub=Hub()
def check(name,ok):record['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save();assert ok,name
def save():out.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
def measured_progress(line):
 if 'Reading from' not in line or 'concurrent_serial_open_rejected' in record:return
 import serial
 try:
  competing=serial.Serial(port,115200,timeout=.1);competing.close();record['concurrent_serial_open_rejected']=False
 except serial.SerialException:record['concurrent_serial_open_rejected']=True
 save()
hub.progress=measured_progress
try:
 # No reset: this must succeed in the physical ROM state established by owner.
 esp=detect_chip(port=port,connect_mode='no-reset',connect_attempts=30)
 try:
  record['ROM_identity']={'chip':esp.CHIP_NAME,'revision':esp.get_chip_revision(),'mac':':'.join(f'{v:02x}' for v in esp.read_mac())}
  check('owner_entered_ROM_without_automatic_reset',esp.CHIP_NAME=='ESP32')
 finally:esp._port.close()
 device=hub.detect(port);m=inspect_manifest(ROOT/'userdata/firmware-hub/library/repair071b/manifest.json');app=next(c for c in m['components'] if c['offset']==0x10000)
 # A fresh verified snapshot in ROM covers current NVS counters/data as well.
 record['private_pre_fault_backup']=hub.backup(device);save()
 for c in m['components']:
  if c['offset']!=0x10000:hub.run(port,'verify-flash',hex(c['offset']),c['path'])
 command=[sys.executable,'-m','esptool','--chip','esp32','--port',port,'--baud','115200','--after','no-reset','write-flash','--flash-mode','dio','--flash-freq','40m','--flash-size','4MB','0x10000',app['path']]
 process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));lines=queue.Queue();captured=[]
 def reader():
  for line in process.stdout:lines.put(line)
  lines.put(None)
 threading.Thread(target=reader,daemon=True).start();deadline=time.monotonic()+90;killed=False
 while time.monotonic()<deadline:
  try:line=lines.get(timeout=.2)
  except queue.Empty:continue
  if line is None:break
  captured.append(line)
  match=re.search(r'Writing at (0x[0-9a-fA-F]+)',line)
  if match and int(match.group(1),16)>0x10000:
   record['interrupted_progress_address']=match.group(1);process.kill();killed=True;break
 if process.poll() is None:process.kill()
 record['process_exit_code']=process.wait(timeout=10)
 (out.with_suffix('.txt')).write_text(''.join(captured),encoding='utf-8')
 check('actual_write_interrupted_after_nonzero_progress',killed and record['process_exit_code']!=0)
 # Keep the chip in ROM: prove the partially written app no longer matches.
 mismatch=False
 try:hub.run(port,'verify-flash','0x10000',app['path'])
 except RuntimeError:mismatch=True
 check('partial_application_digest_mismatch_observed',mismatch)
 before=json.loads(Path(record['private_pre_fault_backup']).read_text())
 for c in before['components']:
  if c['file']=='app0.bin':continue
  if c['file']=='nvs.bin':
   # Compare logical Core settings rather than requiring boot counters to stay
   # byte-identical across ROM transitions. Preserve raw snapshots privately.
   from hub08_nvs_compare import compare
   observed=Path(record['private_pre_fault_backup']).parent/'nvs-after-interruption.bin'
   hub.run(port,'read-flash',hex(c['offset']),hex(c['size']),observed)
   record['NVS_semantic_comparison']=compare(Path(record['private_pre_fault_backup']).parent/c['file'],observed)
   check('fault_preserved_NVS_user_entries',record['NVS_semantic_comparison']['user_entries_equal'])
  else:hub.run(port,'verify-flash',hex(c['offset']),Path(record['private_pre_fault_backup']).parent/c['file']);check('fault_preserved_'+c['file'],True)
 record['state']='Partial application demonstrated; restoring verified same-device snapshot'
 save()
 record['restoration']=hub.restore(record['private_pre_fault_backup'],device)
 check('verified_private_ROM_restore',record['restoration']['status']=='verified')
 for c in m['components']:
  hub.run(port,'verify-flash',hex(c['offset']),c['path']);check('restored_approved_'+c['file'],True)
 hub.run(port,'flash-id',reset=True)
 record['state']='Approved ESP OS restored and reset; healthy boot/semantic data checks follow'
except Exception as e:record['error']=str(e);raise
finally:save()
print(json.dumps(record,indent=2))
