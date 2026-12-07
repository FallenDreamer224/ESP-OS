"""Reproduce the synthetic demonstrations into a fresh local directory."""
from pathlib import Path
import json,sys,time
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from desktop.neural_model import create_model,Model
from desktop.neural_training import dataset,train,split_data,metrics
import argparse
p=argparse.ArgumentParser();p.add_argument('--output-dir',required=True);args=p.parse_args();D=Path(args.output_dir).resolve();D.mkdir(parents=True,exist_ok=True)
if any(D.iterdir()):raise RuntimeError('Use an empty destination; do not overwrite reference evidence')
results=[]
for name in ['XOR','Geometry','Function','Patterns','Anomaly']:
 data=dataset(name,71);top=data['topology'];model=create_model(top,['relu']*(len(top)-2)+['linear'],name.lower(),11)
 result=train(model,data,epochs=350 if name!='XOR' else 450,seed=17);trainset,val,test=split_data(data,17)
 record={'demo':name,'provenance':data['provenance'],'configuration':model.configuration(),'seconds':result['seconds'],'training':{'dataset_seed':71,'initialization_seed':11,'shuffle_seed':17,'epochs':450 if name=='XOR' else 350,'optimizer':'Adam','rate':.01,'batch':32,'normalize':True,'l2':0},'split':result['split'],'metrics':result['test'],'modes':[]}
 for mode in range(3):
  m=model if not mode else model.quantized(mode,trainset[0][:128]);raw=m.encode();Model.decode(raw);path=D/(name.lower()+'-'+str(mode)+'.nn05');path.write_bytes(raw);pred=m.batch(test[0]);ref=model.batch(test[0]);scores={'mode':mode,'file_bytes':len(raw),'arena_bytes':int.from_bytes(raw[16:20],'little'),'max_output_deviation_fp32':float(np.max(np.abs(pred-ref))),'mean_output_deviation_fp32':float(np.mean(np.abs(pred-ref)))}
  if data['task']=='classification':scores['accuracy']=float(np.mean(pred.argmax(1)==test[1]))
  else:scores['mse']=float(np.mean((pred-test[1])**2))
  record['modes'].append(scores)
 (D/(name.lower()+'.json')).write_text(json.dumps({'task':data['task'],'x':data['x'].tolist(),'y':data['y'].tolist(),'provenance':data['provenance']},indent=2))
 results.append(record);print(json.dumps(record),flush=True)
 (D/'training-results.json').write_text(json.dumps({'role':'Desktop NumPy training/reference; not hardware inference','demos':results},indent=2))
