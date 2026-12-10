const {test}=require('node:test');const assert=require('node:assert/strict');
const Stream=require('../firmware/core/remote_web/controller.js').Stream;
const flush=()=>new Promise(resolve=>setImmediate(resolve));
class Socket extends EventTarget {
 constructor(){super();this.protocol='esp-os-remote-v1';this.readyState=0;this.bufferedAmount=0;this.sent=[];}
 open(){this.readyState=1;this.dispatchEvent(new Event('open'));}
 send(value){this.sent.push(value);}
 reply(n,data={ok:true}){this.dispatchEvent(new MessageEvent('message',{data:JSON.stringify({n,data})}));}
 close(){this.readyState=3;this.dispatchEvent(new Event('close'));}
}
function fixture(){let now=0;const socket=new Socket(),timers=new Map();let next=1;const failures=[];const stream=new Stream('ws://192.168.4.1:7342/stream','a'.repeat(32),{manual:true,now:()=>now,socketFactory:()=>socket,setTimeout:callback=>{let id=next++;timers.set(id,callback);return id;},clearTimeout:id=>timers.delete(id),onFatal:e=>failures.push(e.message)});socket.open();return {stream,socket,timers,failures,time:value=>now=value};}
test('heartbeat travels while an action reply is pending, without resending input',async()=>{
 const f=fixture();await f.stream.ready;const action=f.stream.send('/action','click:left');f.time(650);f.stream.tick();assert.deepEqual(f.socket.sent,['1 /action click:left','2 /beat']);assert.equal(f.stream.pending.size,2);
 f.socket.reply(1,{ok:true,id:3});await action;f.socket.reply(2);await flush();assert.equal(f.stream.pending.size,0);assert.equal(f.stream.running,true);f.stream.close();
});
test('presence waits stay bounded when the reply is delayed',async()=>{
 const f=fixture();await f.stream.ready;const action=f.stream.send('/action','move:1,1');f.time(650);f.stream.tick();for(let i=0;i<500;i++){f.time(700+i);f.stream.tick();}assert.equal(f.socket.sent.length,2);assert.equal(f.stream.pending.size,2);const rejected=assert.rejects(action);f.stream.close();await rejected;
});
test('uncertain action timeout closes and never retries',async()=>{
 const f=fixture();await f.stream.ready;const promise=f.stream.send('/action','text:7465737438');const rejected=assert.rejects(promise,/Request timed out/);[...f.timers.values()][0]();await rejected;assert.equal(f.socket.sent.length,1);assert.equal(f.stream.running,false);assert.equal(f.stream.pending.size,0);assert.equal(f.failures.length,1);
});
test('duplicate or out-of-order reply fails closed',async()=>{
 const f=fixture();await f.stream.ready;const promise=f.stream.send('/status');const rejected=assert.rejects(promise,/Invalid controller response/);f.socket.reply(2);await rejected;assert.equal(f.stream.running,false);
});
test('permissions errors do not duplicate or authorize an action',async()=>{
 const f=fixture();await f.stream.ready;const promise=f.stream.send('/action','click:left');const rejected=assert.rejects(promise,/E_PERMISSION/);f.socket.reply(1,{ok:false,code:'E_PERMISSION'});await rejected;assert.equal(f.stream.running,true);assert.equal(f.socket.sent.length,1);f.stream.close();
});
test('socket loss rejects outstanding input and never reconnects',async()=>{
 const f=fixture();await f.stream.ready;const promise=f.stream.send('/action','move:1,0');const rejected=assert.rejects(promise,/closed/);f.socket.close();await rejected;assert.equal(f.stream.running,false);assert.equal(f.socket.sent.length,1);
});
test('missing server replies expire independently of continued sends',async()=>{
 const f=fixture();await f.stream.ready;f.time(650);f.stream.tick();f.time(2100);f.stream.tick();await flush();assert.equal(f.stream.running,false);assert.equal(f.failures.length,1);
});
