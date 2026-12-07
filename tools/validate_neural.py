"""Actual ESP32 NN05 numerical/validation/runtime acceptance. Never simulates device results."""
import argparse,hashlib,json,struct,sys,time,zlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tools'))
from desktop.neural_model import Model,create_model,HEADER,LAYER
from desktop.neural_client import NeuralClient
from desktop.neural_training import split_data
from desktop.filevault import FileVault
from validate_core import connect

def main():
    p=argparse.ArgumentParser();p.add_argument('--label',required=True);p.add_argument('--soak',type=int,default=30);a=p.parse_args()
    if not a.label.replace('-','').isalnum() or len(a.label)>16:raise ValueError('Short fresh label required')
    d=ROOT/'data/phase05'/a.label;d.mkdir(parents=True,exist_ok=True);out=d/'neural.json'
    if out.exists():raise RuntimeError('Preserve earlier evidence, choose a new label')
    result={'tests':[],'models':[],'inferences':0,'build':json.loads((ROOT/'builds/core/sha256.json').read_text())};ns='/n05-'+a.label
    def save():out.write_text(json.dumps(result,indent=2),encoding='utf-8')
    def check(name,ok,detail=None):
        result['tests'].append({'name':name,'status':'passed' if ok else 'failed','detail':detail});save();print(name,bool(ok),flush=True)
        if not ok:raise AssertionError(name)
    with (d/'neural.jsonl').open('w') as e:
        c=connect(e);n=NeuralClient(c);v=FileVault(c)
        def deploy(m):
            path=d/'model.nn05';path.write_bytes(m.encode());r=n.deploy(path,ns+'/model.nn05',v.exists(ns+'/model.nn05'));return r
        def infer(m,values,repeat=1):
            r=n.infer(values,m,repeat);result['inferences']+=r['status']['completed'];ok=r['exact'] if m.mode else all(np.allclose(x,y,rtol=2e-5,atol=2e-5) for x,y in zip(r['trace'],r['reference_trace']));check('complete_layer_tensor_agreement',ok,{'mode':m.mode,'max_raw_difference':r['raw_max_difference']});return r
        try:
            boot=n.call('STATUS')['boots'];result['initial']=n.call('STATUS');n.start('filevault');n.start('neural-lab');check('fresh_namespace',not v.exists(ns));v.call('FV_MKDIR '+ns);check('neural_capabilities',n.call('NN_CAPS')['modes']==['FP32','INT8','INT16'])
            for activation in range(6):
                m=create_model([3,4],[['linear','relu','leaky_relu','sigmoid','tanh','softmax'][activation]],'fixture'+str(activation));m.weights=[np.array([[1,-2,.5],[-.25,.5,2],[3,1,-1],[-1,0,1]],np.float32)];m.biases=[np.array([.5,-1,0,2],np.float32)];m.mean=np.array([.5,-.25,1],np.float32);m.inverse=np.array([2,4,.5],np.float32);deploy(m)
                for x in [[0,0,0],[1,-1,.5],[-10,5,-3],[1000,-1000,1000]]:infer(m,x)
            for mode in [1,2]:
                m=create_model([3,4,2],['leaky_relu','linear'],'integer');m.mode=mode;m.input_exp=-3;m.weight_exp=[-2,-3];m.output_exp=[-2,-1];m.weights=[np.array([[3,-2,1],[-1,2,-3],[4,1,-2],[-4,1,3]],np.int64),np.array([[2,-1,3,-2],[-3,2,-1,4]],np.int64)];m.biases=[np.array([1,-1,2,-2],np.int64),np.array([7,-7],np.int64)];deploy(m)
                for x in [[0,0,0],[.0625,-.0625,.1875],[1,-1,.5],[1e6,-1e6,1e6]]:infer(m,x)
                m.biases[-1]=np.array([2**50,-2**50],np.int64);deploy(m);r=infer(m,[1e6,-1e6,1e6]);check('safe_wide_accumulator_saturation',r['trace'][-1]==[127,-127] if mode==1 else r['trace'][-1]==[32767,-32767])
            for name in ['xor','geometry','function','patterns','anomaly']:
                data=json.loads((ROOT/'examples/neural'/(name+'.json')).read_text());x=np.asarray(data['x'][0],np.float32)
                for mode in range(3):
                    path=ROOT/'examples/neural'/f'{name}-{mode}.nn05';m=Model.decode(path.read_bytes());r=n.deploy(path,ns+'/model.nn05',True);answer=infer(m,x,100);result['models'].append({'demo':name,'configuration':m.configuration(),'upload':r['upload'],'result':answer});save()
                    split=split_data({'x':np.asarray(data['x'],np.float32),'y':np.asarray(data['y']),'task':data['task']},17)[2];subset=[]
                    for vector,truth in zip(split[0][:16],split[1][:16]):
                        actual=infer(m,vector);subset.append({'expected':np.asarray(truth).tolist(),'output':actual['output'],'raw_max_difference':actual['raw_max_difference']})
                    record={'demo':name,'mode':mode,'rows':len(subset),'samples':subset}
                    if data['task']=='classification':record['physical_accuracy']=float(np.mean([int(np.argmax(row['output']))==row['expected'] for row in subset]))
                    else:record['physical_mse']=float(np.mean([(np.asarray(row['output'])-np.asarray(row['expected']))**2 for row in subset]))
                    result.setdefault('physical_accuracy',[]).append(record);save()
            # A relatively large topology; ceiling is a measured model, not a promise for every layout.
            for mode,top in [(0,[64,96,64]),(1,[64,128,80,16]),(2,[64,128,80,16])]:
                m=create_model(top,['relu']*(len(top)-2)+['linear'],'large'+str(mode),4)
                if mode:m=m.quantized(mode,np.random.default_rng(7).uniform(-1,1,(8,64)).astype(np.float32))
                r=deploy(m);answer=infer(m,np.zeros(64),100);result['models'].append({'demo':'maximum_tested','configuration':m.configuration(),'upload':r['upload'],'result':answer});save()
            m=Model.decode((ROOT/'examples/neural/xor-2.nn05').read_bytes());deploy(m);active=m;old=n.call('NN_STATUS')['crc'];base=bytearray(m.encode());mutations=[]
            def altered(name,offset,value,fmt='I',crc=True):
                b=bytearray(base);struct.pack_into('<'+fmt,b,offset,value)
                if crc:struct.pack_into('<I',b,12,0);struct.pack_into('<I',b,12,zlib.crc32(b))
                mutations.append((name,bytes(b)))
            altered('magic',0,0x4c4f4c4c);altered('arena_budget',16,73729);altered('version',4,99,'H');altered('layers',28,7,'H');altered('mode',32,7,'B');altered('input_count',24,0,'H');altered('offset',HEADER.size+8,0);altered('operator',HEADER.size+4,99,'B');altered('scale_exponent',HEADER.size+6,25,'b');altered('declared_arena',16,0);altered('normalization_nan',HEADER.size+len(m.weights)*LAYER.size,float('nan'),'f');mutations.append(('truncated',bytes(base[:-7])));bad=bytearray(base);bad[-1]^=1;mutations.append(('checksum',bytes(bad)))
            for name,raw in mutations:
                local=d/'bad.nn05';local.write_bytes(raw);v.upload(local,ns+'/bad.nn05',v.exists(ns+'/bad.nn05'));response=c.request('NN_LOAD '+ns+'/bad.nn05');check('malformed_'+name+'_rejected',not response['ok'],response['code']);check('failed_replacement_preserves_model',n.call('NN_STATUS')['crc']==old)
            invalid_fp=bytearray((ROOT/'examples/neural/xor-0.nn05').read_bytes());normalization=HEADER.size+2*LAYER.size
            for name,offset,value in [('zero_inverse',normalization+2*4,0.),('weight_nan',normalization+2*8,float('nan')),('bias_infinity',normalization+2*8+2*8*4,float('inf'))]:
                blob=bytearray(invalid_fp);struct.pack_into('<f',blob,offset,value);struct.pack_into('<I',blob,12,0);struct.pack_into('<I',blob,12,zlib.crc32(blob));local=d/'bad.nn05';local.write_bytes(blob);v.upload(local,ns+'/bad.nn05',True);response=c.request('NN_LOAD '+ns+'/bad.nn05');check('physical_numeric_'+name+'_rejected',not response['ok'],response['code']);check('numeric_rejection_preserves_model',n.call('NN_STATUS')['crc']==old)
            original_floor=n.call('STATUS')['floor'];n.call('SET floor 200000');large=ROOT/'examples/neural/large-admission.nn05'
            large_model=create_model([64,96,64],['relu','linear'],'admission',1);large.write_bytes(large_model.encode());v.upload(large,ns+'/large.nn05');prior_crc=n.call('NN_STATUS')['crc'];response=c.request('NN_LOAD '+ns+'/large.nn05')
            # With a small active model this particular candidate may fit; raising floor is not a guaranteed rejection.
            if response['code']=='E_RESOURCE':check('model_memory_rejection_preserves_old',n.call('NN_STATUS')['crc']==prior_crc)
            else:check('admitted_candidate_obeys_floor',response['ok'] and n.call('STATUS')['heap']>200000);deploy(active)
            n.call('SET floor '+str(original_floor));v.call('FV_DELETE '+ns+'/large.nn05');large.unlink()
            for command in ['NN_INPUT 0 nan','NN_INPUT 0 inf','NN_RUN 0','NN_RUN 10001','NN_INPUT 99 1']:
                response=c.request(command);check('malformed_input_rejected',not response['ok'],{'command':command,'code':response['code']})
            # An owned asynchronous job has bounded cancellation and cannot be stolen by a stale ID.
            for off in range(0,active.topology[0],6):n.call('NN_INPUT '+str(off)+' '+','.join('0' for _ in range(min(6,active.topology[0]-off))))
            job=n.call('NN_RUN 10000')['job'];check('wrong_job_cancel_rejected',c.request('NN_CANCEL '+str(job+1))['code']=='E_TRANSFER');n.call('NN_CANCEL '+str(job));check('inference_cancelled',n.call('NN_STATUS')['cancelled'])
            n.call('NN_UNLOAD');check('model_unloaded',not n.call('NN_STATUS')['loaded']);deploy(active);r=infer(active,np.zeros(active.topology[0]));saved_crc=r['status']['crc'];n.call('RESTART');time.sleep(2);c.close();c=connect(e);n=NeuralClient(c);v=FileVault(c);n.start('filevault');n.start('neural-lab');n.call('NN_LOAD '+ns+'/model.nn05');check('model_restart_persistence',n.call('NN_STATUS')['crc']==saved_crc);infer(active,np.zeros(active.topology[0]))
            started=time.monotonic();warm=[]
            while time.monotonic()-started<a.soak:
                r=infer(active,np.ones(active.topology[0])*.25,200);warm.append(n.call('STATUS'))
            result['soak']={'seconds':time.monotonic()-started,'samples':warm};check('sustained_heap_integrity',all(x['heap_integrity'] and not x['safe_mode'] for x in warm));check('sustained_heap_stable',max(x['heap'] for x in warm)-min(x['heap'] for x in warm)<1024)
            n.call('STOP neural-lab');result['final']=n.call('STATUS');check('physical_inference_count',result['inferences']>=1000);check('cleanup_integrity',result['final']['heap_integrity'])
            for name in ['model.nn05','bad.nn05']:v.call('FV_DELETE '+ns+'/'+name)
            v.call('FV_DELETE '+ns)
        except Exception as ex:result['error']=repr(ex);save();raise
        finally:
            if 'original_floor' in locals():
                try:c.request('SET floor '+str(original_floor))
                except Exception:pass
            c.close();save()
    print(json.dumps({'checks':len(result['tests']),'inferences':result['inferences']}))
if __name__=='__main__':main()
