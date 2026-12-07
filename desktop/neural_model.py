"""NN05 v1 model codec and numerical reference. Training/inference roles are explicit."""
from dataclasses import dataclass
import json,math,re,struct,zlib
from pathlib import Path
import numpy as np

ACTIVATIONS=['linear','relu','leaky_relu','sigmoid','tanh','softmax']
MODES=['FP32','INT8','INT16']
HEADER=struct.Struct('<4sHHIIIIHHHHBbH32s')
LAYER=struct.Struct('<HHBBbbIIII8s')
MAX_FILE=65536

def away(x):return np.copysign(np.floor(np.abs(x)+.5),x)
def exponent(maximum,limit):return max(-24,min(24,math.ceil(math.log2(max(float(maximum),1e-12)/limit))))
def quantize(x,exp,limit):return np.clip(away(np.asarray(x,dtype=np.float64)/2.**exp),-limit,limit).astype(np.int64)
def shift(value,bits,limit):
    value=int(value)
    if bits>=0:value=value*(1<<bits)
    else:
        divisor=1<<(-bits);value=(1 if value>=0 else -1)*((abs(value)+divisor//2)//divisor)
    return max(-limit,min(limit,value))
def activate(x,kind):
    x=np.asarray(x,dtype=np.float32)
    if kind==0:return x
    if kind==1:return np.maximum(x,np.float32(0))
    if kind==2:return np.where(x>=0,x,x*np.float32(.125)).astype(np.float32)
    if kind==3:return (np.float32(1)/(np.float32(1)+np.exp(-np.clip(x,-16,16)))).astype(np.float32)
    if kind==4:return np.tanh(np.clip(x,-8,8)).astype(np.float32)
    e=np.exp(np.clip(x-np.max(x,axis=-1,keepdims=True),-80,0)).astype(np.float32)
    return (e/np.sum(e,axis=-1,keepdims=True,dtype=np.float32)).astype(np.float32)

@dataclass
class Model:
    name:str
    weights:list
    biases:list
    activations:list
    mean:np.ndarray
    inverse:np.ndarray
    mode:int=0
    input_exp:int=-7
    weight_exp:list=None
    output_exp:list=None
    def validate(self):
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,31}',self.name):raise ValueError('Model name: 1–31 ASCII letters/digits/_/-')
        if self.mode not in range(3) or not 1<=len(self.weights)<=6 or len(self.biases)!=len(self.weights) or len(self.activations)!=len(self.weights):raise ValueError('Unsupported arithmetic/layer count')
        width=len(self.mean)
        if not 1<=width<=64 or np.shape(self.inverse)!=(width,) or not np.all(np.isfinite(self.mean)) or np.max(np.abs(self.mean))>1e6 or not np.all(np.isfinite(self.inverse)) or np.any(self.inverse<=0) or np.max(self.inverse)>1e6:raise ValueError('Invalid normalization')
        parameters=0
        for w,b,a in zip(self.weights,self.biases,self.activations):
            if np.ndim(w)!=2 or np.shape(w)[1]!=width or not 1<=np.shape(w)[0]<=128 or np.shape(b)!=(len(w),) or a not in range(6):raise ValueError('Invalid dense tensor shape/operator')
            if not np.all(np.isfinite(w)) or not np.all(np.isfinite(b)):raise ValueError('NaN/infinity is forbidden')
            if self.mode and a>2:raise ValueError('Quantized execution supports linear, ReLU and leaky ReLU; nonlinear FP32 operators require FP32 mode')
            if not self.mode and (np.max(np.abs(w))>1e4 or np.max(np.abs(b))>1e6):raise ValueError('FP32 parameter range exceeded')
            if self.mode and (np.max(np.abs(w))>(127 if self.mode==1 else 32767) or np.max(np.abs(b))>2**50):raise ValueError('Integer parameter/accumulator range exceeded')
            parameters+=w.size+b.size;width=len(w)
        if width>64 or parameters>20000:raise ValueError('Maximum output count 64 / parameter count 20,000')
        if self.mode and (self.weight_exp is None or self.output_exp is None or len(self.weight_exp)!=len(self.weights) or len(self.output_exp)!=len(self.weights) or any(type(e) is not int or not -24<=e<=24 for e in [self.input_exp,*self.weight_exp,*self.output_exp])):raise ValueError('Invalid power-of-two quantization metadata')
        return self
    @property
    def topology(self):return [len(self.mean)]+[len(w) for w in self.weights]
    @property
    def parameters(self):return sum(w.size+b.size for w,b in zip(self.weights,self.biases))
    @property
    def macs(self):return sum(w.size for w in self.weights)
    def raw_trace(self,values):
        self.validate();x=np.asarray(values,dtype=np.float32)
        if x.shape!=(len(self.mean),) or not np.all(np.isfinite(x)) or np.max(np.abs(x))>1e6:raise ValueError('Invalid input vector')
        x=((x-self.mean.astype(np.float32))*self.inverse.astype(np.float32)).astype(np.float32)
        if not np.all(np.isfinite(x)) or np.max(np.abs(x))>1e6:raise ValueError('Normalized input range exceeded')
        trace=[]
        if self.mode:x=quantize(x,self.input_exp,127 if self.mode==1 else 32767)
        exp=self.input_exp;limit=127 if self.mode==1 else 32767
        for i,(w,b,a) in enumerate(zip(self.weights,self.biases,self.activations)):
            if not self.mode:
                # Deliberately scalar FP32 operations, independent of BLAS/FMA choices.
                y=np.empty(len(w),dtype=np.float32)
                for row in range(len(w)):
                    acc=np.float32(b[row])
                    for k in range(len(x)):acc=np.float32(acc+np.float32(w[row,k]*x[k]))
                    y[row]=acc
                x=activate(y,a)
                if not np.all(np.isfinite(x)):raise ValueError('Non-finite inference result')
            else:
                sums=w.astype(np.int64)@x.astype(np.int64)+b.astype(np.int64)
                if a==1:sums=np.maximum(sums,0)
                if a==2:sums=np.array([shift(v,-3,2**51) if v<0 else int(v) for v in sums],np.int64)
                x=np.array([shift(v,exp+self.weight_exp[i]-self.output_exp[i],limit) for v in sums],np.int32);exp=self.output_exp[i]
            trace.append(x.copy())
        return trace
    def predict(self,x):
        trace=self.raw_trace(x);return trace[-1].astype(np.float64)*(2.**self.output_exp[-1] if self.mode else 1)
    def batch(self,x):return np.array([self.predict(row) for row in x])
    def encode(self):
        self.validate();n=len(self.weights);offset=HEADER.size+n*LAYER.size+len(self.mean)*8;descriptors=[];payload=bytearray(np.asarray(self.mean,'<f4').tobytes()+np.asarray(self.inverse,'<f4').tobytes())
        for i,(w,b,a) in enumerate(zip(self.weights,self.biases,self.activations)):
            wd=np.asarray(w,['<f4','i1','<i2'][self.mode]).tobytes();bd=np.asarray(b,'<i8' if self.mode else '<f4').tobytes()
            descriptors.append(LAYER.pack(w.shape[1],w.shape[0],a,0,self.weight_exp[i] if self.mode else 0,self.output_exp[i] if self.mode else 0,offset,len(wd),offset+len(wd),len(bd),bytes(8)))
            payload.extend(wd);payload.extend(bd);offset+=len(wd)+len(bd)
        arena=((offset+3)//4)*4+8*max(self.topology)+4*sum(self.topology[1:])+4*self.topology[0]
        if offset>MAX_FILE or arena>MAX_FILE+8192:raise ValueError('Model exceeds 64 KiB file budget')
        header=HEADER.pack(b'NN05',1,HEADER.size,offset,0,arena,self.parameters,self.topology[0],self.topology[-1],n,max(self.topology),self.mode,self.input_exp if self.mode else 0,0,self.name.encode().ljust(32,b'\0'))
        raw=bytearray(header+b''.join(descriptors)+payload);struct.pack_into('<I',raw,12,zlib.crc32(raw));return bytes(raw)
    @classmethod
    def decode(cls,raw):
        if len(raw)<HEADER.size or len(raw)>MAX_FILE:raise ValueError('Invalid model length')
        magic,version,hs,size,crc,arena,params,ni,no,n,mx,mode,ie,res,name=HEADER.unpack_from(raw)
        check=bytearray(raw);struct.pack_into('<I',check,12,0)
        if magic!=b'NN05' or version!=1 or hs!=HEADER.size or size!=len(raw) or zlib.crc32(check)!=crc or res or not 1<=n<=6 or not 1<=ni<=64 or mode>2:raise ValueError('Invalid model header/version/CRC/mode')
        off=hs+n*LAYER.size
        if off+ni*8>len(raw):raise ValueError('Truncated descriptors/normalization')
        mean=np.frombuffer(raw,'<f4',ni,off).copy();inverse=np.frombuffer(raw,'<f4',ni,off+ni*4).copy();off+=ni*8;weights=[];biases=[];acts=[];we=[];oe=[];width=ni
        for i in range(n):
            ins,outs,act,r,wx,ox,wo,wb,bo,bb,padding=LAYER.unpack_from(raw,hs+i*LAYER.size)
            if ins!=width or not 1<=outs<=128 or r or any(padding) or act>5 or wo!=off or wb!=ins*outs*[4,1,2][mode] or bo!=wo+wb or bb!=outs*(8 if mode else 4) or bo+bb>len(raw):raise ValueError('Invalid tensor offsets/shapes/operator')
            weights.append(np.frombuffer(raw,['<f4','i1','<i2'][mode],ins*outs,wo).copy().reshape(outs,ins));biases.append(np.frombuffer(raw,'<i8' if mode else '<f4',outs,bo).copy());acts.append(act);we.append(wx);oe.append(ox);off=bo+bb;width=outs
        m=cls(name.rstrip(b'\0').decode('ascii'),weights,biases,acts,mean,inverse,mode,ie,we,oe).validate()
        if off!=len(raw) or m.topology[-1]!=no or max(m.topology)!=mx or m.parameters!=params or arena!=((len(raw)+3)//4)*4+8*mx+4*sum(m.topology[1:])+4*ni:raise ValueError('Invalid declared model requirements')
        if not mode and (ie or any(we) or any(oe)):raise ValueError('Unexpected FP32 quantization metadata')
        return m
    def quantized(self,mode,calibration):
        if mode not in [1,2] or self.mode:raise ValueError('Quantize a trained FP32 model to INT8 or INT16')
        if any(a>2 for a in self.activations):raise ValueError('Choose linear/ReLU/leaky ReLU for quantized deployment')
        calibration=np.asarray(calibration,np.float32)
        if not len(calibration):raise ValueError('Representative calibration rows required')
        limit=127 if mode==1 else 32767;normalized=(calibration-self.mean)*self.inverse;ie=exponent(np.max(np.abs(normalized)),limit);traces=[self.raw_trace(row) for row in calibration];we=[];oe=[];weights=[];biases=[];previous=ie
        for i,(w,b) in enumerate(zip(self.weights,self.biases)):
            wx=exponent(np.max(np.abs(w)),limit);ox=exponent(max(np.max(np.abs(t[i])) for t in traces),limit)
            weights.append(quantize(w,wx,limit).astype('i1' if mode==1 else '<i2'));scaled=away(np.asarray(b,np.float64)/2.**(previous+wx))
            if np.max(np.abs(scaled))>2**50:raise ValueError('Bias scale exceeds safe int64 budget')
            biases.append(scaled.astype(np.int64));we.append(wx);oe.append(ox);previous=ox
        return Model(self.name[:25]+'-'+MODES[mode].lower(),weights,biases,list(self.activations),self.mean.copy(),self.inverse.copy(),mode,ie,we,oe).validate()
    def configuration(self):return {'version':1,'name':self.name,'topology':self.topology,'activations':[ACTIVATIONS[a] for a in self.activations],'parameters':self.parameters,'macs':self.macs,'mode':MODES[self.mode]}

def create_model(topology,activations,name='model',seed=1):
    if not isinstance(topology,list) or len(topology)<2 or len(topology)>7 or any(type(n) is not int or not 1<=n<=128 for n in topology) or len(activations)!=len(topology)-1:raise ValueError('Invalid topology')
    rng=np.random.default_rng(seed);w=[(rng.standard_normal((b,a))*math.sqrt(2/a)).astype(np.float32) for a,b in zip(topology,topology[1:])]
    return Model(name,w,[np.zeros(n,np.float32) for n in topology[1:]],[ACTIVATIONS.index(a) for a in activations],np.zeros(topology[0],np.float32),np.ones(topology[0],np.float32)).validate()
