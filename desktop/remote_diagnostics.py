"""Bounded in-memory numeric timing evidence. No payloads, credentials or Flash writes."""
import collections,re,threading,time

class RemoteTrace:
    CAPACITY=128
    METRICS=('usb_rtt','poll_gap','host_queue','execution','safety_gap','view_wait')
    LIMITS=(1000,5000,10000,25000,50000,100000,250000,500000,1000000,2000000)
    NUMERIC={'id','session','seq','age_ms','q','elapsed_us','at_ms','generation'}
    KINDS={'usb','host_received','host_executed','revoked','release_complete','safety','target_rejected'}
    def __init__(self):
        self.origin=time.monotonic_ns();self.lock=threading.Lock();self.events=collections.deque(maxlen=self.CAPACITY);self.serial=0;self.overwritten=0
        self.metrics={name:{'count':0,'total_us':0,'max_us':0,'last_us':0,'buckets':[0]*(len(self.LIMITS)+1)} for name in self.METRICS}
    def add(self,kind,**fields):
        if kind not in self.KINDS:raise ValueError('Unknown diagnostic event')
        safe={k:v for k,v in fields.items() if k in self.NUMERIC and type(v) in (int,float) and 0<=v<=2**63}
        for key in ('verb','code'):
            value=fields.get(key)
            if isinstance(value,str) and re.fullmatch('[A-Z_]{1,32}',value):safe[key]=value
        with self.lock:
            self.serial+=1
            if len(self.events)==self.CAPACITY:self.overwritten+=1
            self.events.append({'n':self.serial,'host_us':(time.monotonic_ns()-self.origin)//1000,'kind':kind,**safe})
    def measure(self,name,elapsed_us):
        if name not in self.metrics:raise ValueError('Unknown diagnostic metric')
        value=max(0,int(elapsed_us))
        with self.lock:
            row=self.metrics[name];row['count']+=1;row['total_us']+=value;row['last_us']=value;row['max_us']=max(row['max_us'],value)
            index=next((i for i,limit in enumerate(self.LIMITS) if value<=limit),len(self.LIMITS));row['buckets'][index]+=1
    def snapshot(self):
        with self.lock:
            return {'clock':'host monotonic relative microseconds; independent of device/browser clocks','capacity':self.CAPACITY,'serial':self.serial,'overwritten':self.overwritten,'bucket_upper_us':self.LIMITS,'metrics':{k:{**v,'buckets':list(v['buckets'])} for k,v in self.metrics.items()},'events':list(self.events)}


def decode_diagnostics(data):
    from .protocol import ProtocolError
    scalars={'schema','clock_ms','session','count','overwritten','queue_high','queue_max_ms','ack_max_ms','handler_max_us','receive_max_ms','send_max_ms','tick_gap_max_ms','controller_gap_max_ms'}
    def uint(value):return type(value)==int and 0<=value<=0xffffffff
    if not isinstance(data,dict) or set(data)!=scalars|{'samples','browser_reported'} or any(not uint(data[k]) for k in scalars) or data['schema']!=1 or data['queue_high']>8:
        raise ProtocolError('E_FRAME','Invalid numeric Remote PC diagnostics')
    samples=data['samples'];browser=data['browser_reported']
    if not isinstance(samples,list) or len(samples)>8 or not isinstance(browser,list) or len(browser)!=15 or any(not uint(v) for v in browser):raise ProtocolError('E_FRAME','Diagnostic bounds')
    if len(samples)!=min(8,data['count']) or data['overwritten']!=max(0,data['count']-8):raise ProtocolError('E_FRAME','Diagnostic count mismatch')
    for row in samples:
        if not isinstance(row,list) or len(row)!=10 or any(not uint(v) for v in row) or row[0]==0 or row[1]>4 or row[9]>31:raise ProtocolError('E_FRAME','Invalid trace row')
    return {**data,'samples':[list(row) for row in samples],'browser_reported':list(browser)}
