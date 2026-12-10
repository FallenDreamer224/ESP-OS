'use strict';
// Actual served controller classes; local test only. Private token is stdin-only.
const Scheduler=require('../firmware/core/remote_web/controller.js');
let input='';process.stdin.setEncoding('utf8');process.stdin.on('data',part=>{input+=part;if(input.length>512)process.exit(2);});
process.stdin.on('end',async()=>{
 let link,channel,fatal='',motion,progress,started;const config=JSON.parse(input);input='';
 if(!Number.isFinite(config.seconds)||config.seconds<1||config.seconds>600)throw Error('Invalid test duration');
 const hard=setTimeout(()=>process.exit(2),(config.seconds+15)*1000);hard.unref();
 const result={role:'Actual ESP32 WebSocket and served scheduler; deterministic USB ACKs, no Windows input',requests:{},rtt_ms:[],max_pending:0,max_queue:0,max_motion:0,max_buffered:0};
 try {
  link=new Scheduler.Stream('ws://192.168.4.1:7342/stream',config.token,{socketFactory:(url,protocols)=>new WebSocket(url,{protocols,headers:{Origin:'http://192.168.4.1:7342'}}),onFatal:error=>{fatal=error.message;}});
  await link.ready;started=performance.now();const send=link.send.bind(link);
  link.send=(path,payload='')=>{
   const before=link.sequence,began=performance.now(),promise=send(path,payload),actual=link.sequence!==before;
   if(actual)promise.then(()=>{result.requests[path]=(result.requests[path]||0)+1;result.rtt_ms.push(performance.now()-began);},()=>{});
   return promise;
  };
  channel=new Scheduler((path,payload)=>link.send(path,payload),{onFatal:error=>{fatal=error.message;}});
  motion=setInterval(()=>{
   const seconds=(performance.now()-started)/1000;
   if(seconds%60<20)channel.move(1,-1);
   result.max_pending=Math.max(result.max_pending,link.pending.size);result.max_queue=Math.max(result.max_queue,channel.queue.length);result.max_motion=Math.max(result.max_motion,channel.motion?1:0);result.max_buffered=Math.max(result.max_buffered,link.socket.bufferedAmount);
  },20);
  progress=setInterval(()=>console.log(JSON.stringify({progress_s:(performance.now()-started)/1000,requests:result.requests,pending:link.pending.size})),30000);
  while((performance.now()-started)/1000<config.seconds&&link.running&&channel.running)await new Promise(resolve=>setTimeout(resolve,100));
  clearInterval(motion);motion=null;channel.stop();const deadline=performance.now()+2100;while(channel.inFlight&&performance.now()<deadline)await new Promise(resolve=>setTimeout(resolve,20));
  result.seconds=(performance.now()-started)/1000;
  if(link.running&&!fatal)result.final_state=(await link.send('/status')).state;
  result.error=fatal||null;result.last_sequence=link.sequence;result.coalesced=channel.coalesced;result.local_dropped=channel.dropped;
 }catch(error){result.error=error.message;}
 finally{
  if(progress)clearInterval(progress);if(motion)clearInterval(motion);if(channel)channel.stop();if(link)link.close();result.pending_after_close=link?link.pending.size:0;
 }
 console.log(JSON.stringify(result));process.exitCode=result.error?1:0;
});
