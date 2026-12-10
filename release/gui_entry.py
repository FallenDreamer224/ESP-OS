"""Frozen application entry. Only compiled, fixed validation modes are supported."""
import os,sys
from desktop.runtime import initialize

if '--data-dir' in sys.argv:
 i=sys.argv.index('--data-dir');os.environ['ESP_OS_DATA_DIR']=sys.argv[i+1];del sys.argv[i:i+2]
initialize()
if len(sys.argv)>1:
 from desktop.release_validation import dispatch
 dispatch(sys.argv[1:])
else:
 from desktop.main import main
 main()
