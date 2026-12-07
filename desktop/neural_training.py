"""Bounded local NumPy datasets, deterministic splits and cancellable mini-batch training."""
import csv,json,time,zipfile
from pathlib import Path
import numpy as np
from .neural_model import Model,create_model,activate

def dataset(name,seed=1):
    rng=np.random.default_rng(seed)
    if name=='XOR':
        x=np.tile(np.array([[0,0],[0,1],[1,0],[1,1]],np.float32),(100,1));y=np.tile([0,1,1,0],100);task='classification';top=[2,8,2]
    elif name=='Geometry':
        x=rng.uniform(-1,1,(900,2)).astype(np.float32);y=(np.sum(x*x,axis=1)<.5).astype(int);task='classification';top=[2,16,8,2]
    elif name=='Function':
        x=rng.uniform(-1,1,(700,1)).astype(np.float32);y=(.5*x*x+.2*x).astype(np.float32);task='regression';top=[1,16,16,1]
    elif name=='Patterns':
        bases=np.array([[1,0,0,0,1,0,0,1,0],[0,0,0,1,1,1,0,0,0],[1,0,0,0,1,0,0,0,1]],np.float32);y=np.arange(600)%3;x=bases[y].copy();x=np.clip(x+rng.normal(0,.08,x.shape),0,1).astype(np.float32);task='classification';top=[9,12,3]
    elif name=='Anomaly':
        x=rng.uniform(-1,1,(900,3)).astype(np.float32);y=(np.sum(x*x,axis=1)>.9).astype(int);task='classification';top=[3,12,8,2]
    else:raise ValueError('Unknown demonstration')
    return {'name':name,'x':x,'y':y,'task':task,'topology':top,'provenance':'Synthetic, generated locally by ESP OS NumPy routines; no external dataset.'}

def validate_data(x,y,task):
    x=np.asarray(x,np.float32);y=np.asarray(y)
    if x.ndim!=2 or not 10<=len(x)<=20000 or not 1<=x.shape[1]<=64 or len(y)!=len(x) or not np.all(np.isfinite(x)) or np.max(np.abs(x))>1e6:raise ValueError('Dataset needs 10–20,000 finite rows and 1–64 inputs')
    if task=='classification':
        if y.ndim!=1 or not np.all(np.isfinite(y)) or np.any(y!=y.astype(int)) or np.min(y)<0 or np.max(y)>63 or set(np.unique(y))!=set(range(int(np.max(y))+1)):raise ValueError('Classification targets must be contiguous integer labels from zero')
        y=y.astype(np.int64)
    elif task=='regression':
        if y.ndim==1:y=y[:,None]
        if y.ndim!=2 or not 1<=y.shape[1]<=64 or not np.all(np.isfinite(y)) or np.max(np.abs(y))>1e6:raise ValueError('Invalid regression targets')
        y=y.astype(np.float32)
    else:raise ValueError('Unsupported task')
    return x,y

def import_dataset(path,inputs=None,targets=None,task='classification'):
    p=Path(path)
    if p.stat().st_size>16*1024*1024:raise ValueError('Dataset file exceeds 16 MiB')
    if p.suffix.lower()=='.json':
        d=json.loads(p.read_text());x,y=validate_data(d['x'],d['y'],d.get('task',task));return {'name':p.stem,'x':x,'y':y,'task':d.get('task',task)}
    if p.suffix.lower()=='.npz':
        with zipfile.ZipFile(p) as z:
            if sum(i.file_size for i in z.infolist())>16*1024*1024:raise ValueError('Uncompressed dataset exceeds 16 MiB')
        with np.load(p,allow_pickle=False) as d:x,y=validate_data(d['x'],d['y'],task)
        return {'name':p.stem,'x':x,'y':y,'task':task}
    if p.suffix.lower() not in ['.csv','.npy']:raise ValueError('Use CSV, JSON, NPY or NPZ')
    if p.suffix.lower()=='.npy':a=np.load(p,allow_pickle=False,mmap_mode='r')
    else:
        rows=[]
        with p.open(newline='',encoding='utf-8-sig') as f:
            for row in csv.reader(f):
                if len(rows)>20000 or len(row)>128:raise ValueError('Dataset table exceeds row/column limits')
                rows.append(row)
        if not rows:raise ValueError('Empty CSV')
        a=np.asarray(rows)
    if a.ndim!=2:raise ValueError('Dataset table must have two dimensions')
    ins=inputs if inputs is not None else list(range(a.shape[1]-1));outs=targets if targets is not None else [a.shape[1]-1]
    if not ins or not outs or set(ins)&set(outs) or any(type(i) is not int or i<0 or i>=a.shape[1] for i in ins+outs):raise ValueError('Invalid input/target column selection')
    try:x=np.asarray(a[:,ins],np.float32)
    except ValueError:
        a=a[1:];x=np.asarray(a[:,ins],np.float32)
    y=a[:,outs];labels=None
    if task=='classification' and len(outs)==1:
        y=y[:,0]
        try:y=np.asarray(y,float)
        except ValueError:
            labels=sorted(set(str(v) for v in y));mapping={v:i for i,v in enumerate(labels)};y=np.array([mapping[str(v)] for v in y])
    x,y=validate_data(x,y,task)
    return {'name':p.stem,'x':x,'y':y,'task':task,'labels':labels}


def split_data(data,seed=1,validation=.2,test=.2):
    x,y=validate_data(data['x'],data['y'],data['task'])
    if not .05<=validation<=.4 or not .05<=test<=.4 or validation+test>=.8:raise ValueError('Invalid split fractions')
    ids=np.random.default_rng(seed).permutation(len(x));n=int(len(x)*(1-validation-test));m=int(len(x)*(1-test));return [(x[a],y[a]) for a in [ids[:n],ids[n:m],ids[m:]]]

def forward(model,x):
    a=((x-model.mean)*model.inverse).astype(np.float32);values=[a];pre=[]
    for w,b,k in zip(model.weights,model.biases,model.activations):
        z=(a@w.T+b).astype(np.float32);pre.append(z);a=activate(z,k);values.append(a)
    return values,pre

def metrics(model,x,y,task):
    out=forward(model,x)[0][-1]
    if task=='classification':
        probs=activate(out,5) if model.activations[-1]!=5 else out;loss=float(-np.log(np.clip(probs[np.arange(len(y)),y],1e-9,1)).mean());pred=out.argmax(1);c=np.zeros((out.shape[1],out.shape[1]),int)
        for truth,p in zip(y,pred):c[truth,p]+=1
        return {'loss':loss,'accuracy':float(np.mean(pred==y)),'confusion':c.tolist()}
    error=out-y;return {'loss':float(np.mean(error*error)),'mae':float(np.mean(np.abs(error)))}

def train(model,data,epochs=300,rate=.01,batch=32,optimizer='Adam',l2=0,seed=1,normalize=True,cancel=lambda:False,progress=lambda d:None,validation_fraction=.2,test_fraction=.2):
    if model.mode or not 1<=epochs<=10000 or not 1e-6<=rate<=1 or not 1<=batch<=1024 or optimizer not in ['Adam','SGD'] or not 0<=l2<=1:raise ValueError('Invalid training configuration')
    trainset,val,test=split_data(data,seed,validation_fraction,test_fraction);x,y=trainset;task=data['task'];expected=int(np.max(data['y']))+1 if task=='classification' else np.asarray(data['y']).reshape(len(data['y']),-1).shape[1]
    if x.shape[1]!=model.topology[0] or model.topology[-1]!=expected:raise ValueError('Dataset dimensions do not match network')
    if task=='classification' and model.activations[-1] not in [0,5]:raise ValueError('Cross-entropy requires final linear logits or softmax')
    if normalize:model.mean=np.mean(x,axis=0,dtype=np.float64).astype(np.float32);model.inverse=(1/np.maximum(np.std(x,axis=0),1e-5)).astype(np.float32)
    params=[p for pair in zip(model.weights,model.biases) for p in pair];mom=[np.zeros_like(p) for p in params];vel=[np.zeros_like(p) for p in params];rng=np.random.default_rng(seed);step=0;history=[];start=time.monotonic()
    for epoch in range(epochs):
        ids=rng.permutation(len(x))
        for begin in range(0,len(x),batch):
            if cancel():return {'model':model,'history':history,'cancelled':True,'seconds':time.monotonic()-start}
            indices=ids[begin:begin+batch];xb=x[indices];yb=y[indices];values,zs=forward(model,xb);out=values[-1]
            if task=='classification':delta=activate(out,5) if model.activations[-1]!=5 else out.copy();delta=delta.copy();delta[np.arange(len(yb)),yb]-=1;delta/=len(yb)
            else:delta=2*(out-yb)/out.size
            grads=[]
            for layer in range(len(model.weights)-1,-1,-1):
                k=model.activations[layer];z=zs[layer];a=values[layer+1]
                if not (task=='classification' and layer==len(model.weights)-1):
                    if k==1:delta=delta*(z>0)
                    elif k==2:delta=delta*np.where(z>=0,1,.125)
                    elif k==3:delta=delta*a*(1-a)*(np.abs(z)<16)
                    elif k==4:delta=delta*(1-a*a)*(np.abs(z)<8)
                    elif k==5:delta=a*(delta-np.sum(delta*a,axis=1,keepdims=True))
                gw=delta.T@values[layer]+l2*model.weights[layer];gb=delta.sum(0);grads[0:0]=[gw,gb];delta=delta@model.weights[layer]
            step+=1
            for i,(p,g) in enumerate(zip(params,grads)):
                g=np.clip(g,-100,100)
                if optimizer=='Adam':mom[i]=.9*mom[i]+.1*g;vel[i]=.999*vel[i]+.001*g*g;update=(mom[i]/(1-.9**step))/(np.sqrt(vel[i]/(1-.999**step))+1e-8)
                else:update=g
                p-=np.float32(rate)*update
                if not np.all(np.isfinite(p)):raise ValueError('Training diverged; reduce learning rate')
        row={'epoch':epoch+1,'train':metrics(model,x,y,task),'validation':metrics(model,*val,task),'seconds':time.monotonic()-start};history.append(row)
        if len(history)>1000:history.pop(0)
        progress(row)
    model.validate();return {'model':model,'history':history,'cancelled':False,'seconds':time.monotonic()-start,'test':metrics(model,*test,task),'split':{'train':len(x),'validation':len(val[0]),'test':len(test[0]),'seed':seed}}
