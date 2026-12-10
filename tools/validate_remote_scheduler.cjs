'use strict';
// Developer-only actual AP test; credentials arrive on private stdin, never argv/logs.
const Scheduler=require('../firmware/core/remote_web/controller.js');
let input='';process.stdin.setEncoding('utf8');
process.stdin.on('data',part=>{input+=part;if(input.length>512)process.exit(2);});
process.stdin.on('end',async()=>{
 const config=JSON.parse(input);input='';let sequence=0,channel,fatal='',active=0;
 const result={role:'Actual served controller scheduler against ESP32 HTTP; deterministic USB ACK fixture; no Windows input',seconds:0,requests:{},rtt_ms:[],max_queue:0,max_pending_motion:0};
 const started=performance.now();
 async function send(path,payload){
  active++;const abort=new AbortController(),timer=setTimeout(()=>abort.abort(),2000),begin=performance.now();
  try{
   const response=await fetch('http://192.168.4.1:7342'+path,{method:'POST',headers:{Origin:'http://192.168.4.1:7342','Content-Type':'text/plain',Authorization:'Bearer '+config.token},body:String(++sequence)+(payload?' '+payload:''),signal:abort.signal});
   const value=await response.json();if(!response.ok||!value.ok)throw Error(value.reason||value.code||'HTTP_'+response.status);
   result.requests[path]=(result.requests[path]||0)+1;result.rtt_ms.push(performance.now()-begin);return value;
  }finally{clearTimeout(timer);active--;}
 }
 channel=new Scheduler(send,{onFatal:error=>{fatal=error.name==='AbortError'?'request_timeout':error.message;}});
 const motion=setInterval(()=>{
  if(performance.now()-started<30000)channel.move(1,-1);
  result.max_queue=Math.max(result.max_queue,channel.queue.length);result.max_pending_motion=Math.max(result.max_pending_motion,channel.motion?1:0);
 },20);
 while(performance.now()-started<60000&&channel.running)await new Promise(resolve=>setTimeout(resolve,100));
 clearInterval(motion);channel.stop();const deadline=performance.now()+2200;while(active&&performance.now()<deadline)await new Promise(resolve=>setTimeout(resolve,20));
 result.seconds=(performance.now()-started)/1000;result.error=fatal||null;result.last_sequence=sequence;result.coalesced=channel.coalesced;result.dropped=channel.dropped;result.outstanding=active;
 console.log(JSON.stringify(result));process.exitCode=fatal||active?1:0;
});
