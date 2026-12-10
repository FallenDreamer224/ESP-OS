const {test}=require('node:test');
const assert=require('node:assert/strict');
const Scheduler=require('../firmware/core/remote_web/controller.js');
const flush=()=>new Promise(resolve=>setImmediate(resolve));

test('continuous pointer input has one coalesced unsent movement and stops at release',async()=>{
  let now=0,finish;const calls=[];
  const channel=new Scheduler((path,payload)=>{calls.push([path,payload]);return new Promise(resolve=>finish=resolve);},{manual:true,now:()=>now});
  channel.move(1,1);channel.pump();await flush();
  for(let i=0;i<10000;i++)channel.move(1,1);
  channel.clearMotion();now=100;finish({ok:true,id:1});await flush();channel.pump();await flush();
  assert.equal(calls.length,1);assert.equal(channel.queue.length,0);assert.equal(channel.motion,null);channel.stop();
});
test('queued clicks are bounded and never execute after their local deadline',async()=>{
  let now=0,finish;const sent=[],messages=[];
  const channel=new Scheduler((path,payload)=>{if(path==='/action')sent.push(payload);return new Promise(resolve=>finish=resolve);},{manual:true,now:()=>now,onBusy:m=>messages.push(m)});
  channel.enqueue('/action','click:left');await flush();
  for(let i=0;i<10;i++)channel.enqueue('/action','click:right');
  assert.equal(channel.queue.length,4);now=700;finish({ok:true,id:1});await flush();
  assert.deepEqual(sent,['click:left']);assert.equal(channel.queue.length,0);assert.ok(messages.length>0);channel.stop();
});
test('uncertain action failure stops the channel without resending',async()=>{
  let failures=0,calls=0;
  const channel=new Scheduler(()=>{calls++;return Promise.reject(Error('Request timed out'));},{manual:true,onFatal:()=>failures++});
  channel.enqueue('/action','text:6869');await flush();await flush();
  channel.move(10,10);channel.pump();assert.equal(calls,1);assert.equal(failures,1);assert.equal(channel.running,false);
});
test('idle controller sends a lightweight heartbeat',async()=>{
  let now=0;const sent=[];
  const channel=new Scheduler((path)=>{sent.push(path);return Promise.resolve({ok:true});},{manual:true,now:()=>now});
  now=650;channel.pump();await flush();assert.equal(sent[0],'/beat');channel.stop();
});
test('an unsent Down followed by Up is cancelled locally',async()=>{
  let finish;const sent=[];
  const channel=new Scheduler((path,payload)=>{sent.push(payload);return new Promise(resolve=>finish=resolve);},{manual:true,now:()=>0});
  channel.enqueue('/action','click:left');await flush();channel.enqueue('/action','kdown:shift');channel.enqueue('/action','kup:shift');
  finish({ok:true,id:1});await flush();assert.deepEqual(sent,['click:left']);channel.stop();
});
test('release is admitted even when ordinary action slots are full',async()=>{
  const channel=new Scheduler(()=>new Promise(()=>{}),{manual:true,now:()=>0});
  channel.enqueue('/action','mdown:left');await flush();for(let i=0;i<4;i++)channel.enqueue('/action','click:left');
  assert.equal(channel.enqueue('/action','mup:left'),true);assert.equal(channel.queue[0].payload,'mup:left');assert.ok(channel.queue.length<=4);channel.stop();
});

test('a slow reply triggers an immediate heartbeat using request-start time',async()=>{
  let now=0,finish;const paths=[];
  const channel=new Scheduler((path)=>{paths.push(path);return new Promise(resolve=>finish=resolve);},{manual:true,now:()=>now});
  channel.enqueue('/action','click:left');await flush();
  now=1800;finish({ok:true,id:1});await flush();
  assert.deepEqual(paths,['/action','/beat']);assert.equal(channel.inFlight,true);channel.stop();
});
