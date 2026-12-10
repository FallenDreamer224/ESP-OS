"""Read-only idle host-agent process benchmark; never enables control or USB."""
from pathlib import Path
import json,statistics,sys,time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import psutil
from desktop.remote_agent import HostAgent
def main():
 target=ROOT/'data/phase07/host-idle.json';assert not target.exists()
 agent=HostAgent();process=psutil.Process();time.sleep(2);process.cpu_percent(None);samples=[];began=time.monotonic()
 try:
  for _ in range(10):
   time.sleep(1);samples.append({'cpu_percent':process.cpu_percent(None),'rss_bytes':process.memory_info().rss,'enabled':agent.enabled})
 finally:agent.shutdown()
 result={'scope':'Separate Python process with HostAgent executor and psutil/NVIDIA/audio monitoring; control disabled, no desktop UI/USB/guardian; not active-input or peak usage','seconds':time.monotonic()-began,'samples':samples,'CPU_median_percent':statistics.median(x['cpu_percent'] for x in samples),'RSS_median_bytes':statistics.median(x['rss_bytes'] for x in samples),'Windows_elevated':bool(__import__('ctypes').windll.shell32.IsUserAnAdmin())}
 assert not any(x['enabled'] for x in samples);target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
