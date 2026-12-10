"""Console helper with real private pipe streams; never a network listener."""
import sys
if sys.stdout:sys.stdout.reconfigure(encoding='utf-8',errors='replace')
if sys.stderr:sys.stderr.reconfigure(encoding='utf-8',errors='replace')
if len(sys.argv)<2:raise SystemExit('ESP OS Tools: --esptool or --guard only')
mode=sys.argv.pop(1)
if mode=='--guard':
 if len(sys.argv)!=2 or not sys.argv[1].isdigit():raise SystemExit('Parent PID required')
 from desktop.remote_guardian import main
 main()
elif mode=='--esptool':
 import esptool
 esptool._main()
else:raise SystemExit('Unknown helper mode')
