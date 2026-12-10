const {test}=require('node:test');const assert=require('node:assert/strict');const {Stream}=require('../firmware/core/remote_web/controller.js');
test('a delayed browser timer cannot admit a reply past the existing two-second deadline',async()=>{
 let now=0;const socket=new EventTarget();Object.assign(socket,{protocol:'esp-os-remote-v1',readyState:0,bufferedAmount:0,send(){},close(){this.readyState=3;}});
 const link=new Stream('ws://192.168.4.1:7342/stream','a'.repeat(32),{manual:true,now:()=>now,socketFactory:()=>socket,setTimeout:()=>1,clearTimeout(){}});socket.readyState=1;socket.dispatchEvent(new Event('open'));await link.ready;
 const sent=link.send('/action','move:1,0'),failure=assert.rejects(sent,/Request timed out/);now=2100;socket.dispatchEvent(new MessageEvent('message',{data:JSON.stringify({n:1,data:{ok:true,id:1}})}));await failure;assert.equal(link.running,false);assert.equal(link.metrics.ackCount,0);
});
