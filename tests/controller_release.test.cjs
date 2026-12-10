const {test}=require('node:test');const assert=require('node:assert/strict');const Scheduler=require('../firmware/core/remote_web/controller.js');const flush=()=>new Promise(r=>setImmediate(r));
test('release bypasses one slow main reply within the existing two-wait limit',async()=>{
 const sent=[],done=[];const s=new Scheduler((path,payload)=>{sent.push([path,payload]);return new Promise(r=>done.push(r));},{manual:true,now:()=>0,canUrgent:()=>sent.length<2});
 s.enqueue('/action','mdown:left');await flush();s.enqueue('/action','mup:left');await flush();assert.deepEqual(sent,[['/action','mdown:left'],['/action','mup:left']]);assert.equal(s.urgentInFlight,true);
 s.enqueue('/action','click:left');await flush();assert.equal(sent.length,2);done[0]({ok:true,id:1});await flush();assert.equal(sent.length,2);s.stop();done[1]({ok:true,id:2});await flush();
});
test('an occupied presence slot keeps release unsent without duplicating it',async()=>{
 let slot=false;const sent=[];const s=new Scheduler((path,payload)=>{sent.push(payload);return new Promise(()=>{});},{manual:true,now:()=>0,canUrgent:()=>slot});s.enqueue('/action','mdown:left');await flush();s.enqueue('/action','mup:left');await flush();assert.equal(sent.length,1);assert.equal(s.queue[0].payload,'mup:left');slot=true;s.pump();await flush();s.pump();assert.deepEqual(sent,['mdown:left','mup:left']);s.stop();
});
