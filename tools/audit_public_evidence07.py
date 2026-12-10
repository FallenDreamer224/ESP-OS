"""Check Phase0.7 JSON evidence for unredacted credential fields without printing values."""
import argparse,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SECRET={'password','token','pairing_code','host_key','owner_key','authorization','nonce','credential'}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--label',required=True);parser.add_argument('--phase',choices=['07','08','09'],default='07');a=parser.parse_args()
    if not a.label.isascii() or not a.label.replace('-','').isalnum():raise ValueError('Fresh short label required')
    folder=ROOT/('data/phase'+a.phase);output=folder/(a.label+'-evidence-scan.json')
    if output.exists():raise RuntimeError('Preserve previous scan evidence')
    findings=[];errors=[];files=0
    def scan(value,path,file):
        if isinstance(value,dict):
            for key,item in value.items():
                place=path+'.'+key
                if isinstance(item,str) and item and item not in ['<redacted>','unavailable','not supplied'] and (key.lower() in SECRET or key.lower()=='code' and re.fullmatch(r'\d{6}',item)):
                    findings.append({'file':str(file.relative_to(ROOT)).replace('\\','/'),'field':place,'kind':'potential_credential','length':len(item)})
                scan(item,place,file)
        elif isinstance(value,list):
            for i,item in enumerate(value):scan(item,path+'['+str(i)+']',file)
    for file in folder.rglob('*'):
        if not file.is_file() or file.suffix not in ['.json','.jsonl']:continue
        files+=1
        try:
            with file.open(encoding='utf-8') as stream:
                if file.suffix=='.json':scan(json.load(stream),'$',file)
                else:
                    for i,line in enumerate(stream,1):
                        if not line.strip():continue
                        try:scan(json.loads(line),'line'+str(i),file)
                        except ValueError:errors.append({'file':str(file.relative_to(ROOT)),'line':i})
        except (ValueError,UnicodeError):errors.append({'file':str(file.relative_to(ROOT))})
    result={'scope':'Known credential field names in Phase07 JSON/JSONL; not a comprehensive secret detector. Values are never printed. Native live log may grow after this scan.','files_checked':files,'findings':findings,'parse_errors':errors,'status':'passed' if not findings and not errors else 'failed'}
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,indent=2))
    if result['status']!='passed':raise SystemExit(1)
if __name__=='__main__':main()
