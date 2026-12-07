"""Physical Neural Lab client. No fallback to desktop inference."""
import hashlib,json,time,zlib
from pathlib import Path
import numpy as np
from .studio import Studio
from .filevault import FileVault,remote_path
from .protocol import ProtocolError
from .neural_model import Model

class NeuralClient(Studio):
    def deploy(self,local,path,replace=False):
        local=Path(local)
        if local.stat().st_size>65536:raise ValueError('NN05 model exceeds 64 KiB')
        raw=local.read_bytes();model=Model.decode(raw);expected_crc=int.from_bytes(raw[12:16],'little');expected_sha=hashlib.sha256(raw).hexdigest();self.start('filevault');self.start('neural-lab');vault=FileVault(self.client,self.cancel,self.progress)
        upload=vault.upload(local,path,replace)
        if upload['sha256']!=expected_sha:raise ProtocolError('E_MODEL','Local model changed during deployment; active model was not replaced')
        self.check_cancel();self.call('NN_CHECK '+remote_path(path));self.call('NN_LOAD '+remote_path(path));status=self.call('NN_STATUS')
        if status['crc']!=expected_crc:raise ProtocolError('E_MODEL','Device model CRC differs')
        return {'status':status,'upload':upload,'configuration':model.configuration()}
    def infer(self,values,model,repeat=1,timeout=60):
        values=np.asarray(values,np.float32)
        if values.shape!=(model.topology[0],) or not np.all(np.isfinite(values)):raise ValueError('Input dimensions/values do not match model')
        before=self.call('NN_STATUS')
        if before['crc']!=int.from_bytes(model.encode()[12:16],'little'):raise ProtocolError('E_MODEL','Active model does not match selected local model; deploy it first')
        started=time.monotonic()
        for offset in range(0,len(values),6):self.check_cancel();self.call('NN_INPUT '+str(offset)+' '+','.join(format(float(x),'.9g') for x in values[offset:offset+6]))
        job=self.call('NN_RUN '+str(repeat))['job']
        try:
            while True:
                self.check_cancel();status=self.call('NN_STATUS')
                if status['job']!=job:raise ProtocolError('E_STATE','Inference job changed')
                self.progress({'kind':'neural','stage':'inference','done':status['completed'],'total':repeat})
                if not status['busy']:break
                if time.monotonic()-started>timeout:raise ProtocolError('E_TIMEOUT','Inference deadline exceeded')
                time.sleep(.015)
            if not status['ready']:raise ProtocolError(status['error'] if status['error']!='OK' else 'E_CANCELLED','Device inference did not complete')
            info=self.call('NN_VIEW')
            if info['job']!=job or info['model_crc']!=status['crc'] or info['mode']!=model.mode or info['count']!=sum(model.topology[1:]):raise ProtocolError('E_FRAME','Neural trace metadata mismatch')
            raw,transfer=self.asset(info);flat=np.frombuffer(raw,'<i4' if model.mode else '<f4').copy();trace=[];at=0
            for n in model.topology[1:]:trace.append(flat[at:at+n]);at+=n
            reference=model.raw_trace(values);difference=max(float(np.max(np.abs(a.astype(float)-b.astype(float)))) for a,b in zip(trace,reference));exact=all(np.array_equal(a,b) for a,b in zip(trace,reference))
            output=trace[-1].astype(float)*(2.**model.output_exp[-1] if model.mode else 1)
            return {'origin':'ESP32','model':model.configuration(),'inputs':values.tolist(),'output':output.tolist(),'trace':[a.tolist() for a in trace],'reference_trace':[a.tolist() for a in reference],'raw_max_difference':difference,'exact':exact,'comparison_passed':exact if model.mode else all(np.allclose(a,b,rtol=2e-5,atol=2e-5) for a,b in zip(trace,reference)),'status':status,'seconds':time.monotonic()-started,'transfer_seconds':transfer,'requested_inferences':repeat}
        except Exception:
            try:self.call('NN_CANCEL '+str(job))
            except Exception:pass
            raise

def dispatch_neural(studio,operation,args):
    c=NeuralClient(studio.client,studio.cancel,studio.progress)
    if operation=='neural_library':c.start('filevault');return {'path':args['path'],'models':[e for e in FileVault(c.client).listing(args['path']) if e['name'].endswith('.nn05')]}
    if operation=='neural_deploy':return c.deploy(**args)
    if operation=='neural_status':c.start('neural-lab');return c.call('NN_STATUS')
    if operation=='neural_unload':return c.call('NN_UNLOAD')
    if operation=='neural_load':c.start('filevault');c.start('neural-lab');c.call('NN_LOAD '+remote_path(args['path']));return c.call('NN_STATUS')
    if operation in ['neural_infer','neural_batch']:
        model=Model.decode(Path(args['model']).read_bytes())
        if operation=='neural_infer':return c.infer(args['values'],model,args.get('repeat',1))
        rows=args['rows']
        if not 1<=len(rows)<=256:raise ValueError('Batch limit 256 rows')
        results=[]
        for row in rows:c.check_cancel();results.append(c.infer(row,model));c.progress({'kind':'neural','stage':'batch','done':len(results),'total':len(rows)})
        return {'origin':'ESP32','results':results}
    raise ProtocolError('E_COMMAND',operation)
